"""지식 산출물용 게이트 매크로.

지식 파일(TTL·단위 지식 본문)은 데이터 타깃이고, 검사 게이트(노트 6.7절)는 테스트 타깃이다.
`bazel test //...` 가 곧 게이트 전체 실행이다.
"""

# OntologyModuleInfo 는 모듈 IRI·원본 파일의 원본이다 — kb_owl_catalog 가 읽는다
load("//defs:kb.bzl", "OntologyModuleInfo")
load("@bazel_skylib//rules:build_test.bzl", "build_test")
load("@bazel_skylib//rules:common_settings.bzl", "BuildSettingInfo")
load("@kb_pip//:requirements.bzl", "requirement")
load("@rules_python//python:defs.bzl", "py_binary", "py_test")

_VALIDATE_SRCS = [
    Label("//tools:validate.py"),
    Label("//tools:kb_lib.py"),
    Label("//tools:chunk2kg.py"),  # kb_lib.load_residency 가 PLANES·LEVELS 리터럴 읽기를 여기서 import 한다 (오케스트레이터 판정 2026-09-27)
]

_LINT_SRCS = [
    Label("//tools:chunk_lint.py"),
    Label("//tools:chunk2kg.py"),  # 주석 본문의 파서 comment_form — 게이트와 방출기가 같은 판정을 쓴다 (p7-commentary-form)
    Label("//tools:kb_lib.py"),
]

_DOCCHECK_SRCS = [
    Label("//tools:doccheck.py"),
    Label("//tools:kb_lib.py"),
    Label("//tools:chunk2kg.py"),  # kb_lib.load_residency 가 PLANES·LEVELS 리터럴 읽기를 여기서 import 한다 (오케스트레이터 판정 2026-09-27)
]

_GENDOC_SRCS = [
    Label("//tools:gendoc.py"),
    Label("//tools:kb_lib.py"),
    Label("//tools:chunk2kg.py"),  # kb_lib.load_residency 가 PLANES·LEVELS 리터럴 읽기를 여기서 import 한다 (오케스트레이터 판정 2026-09-27)
]

_RUNNER_ENV_SRCS = [
    Label("//tools:vv_run_env_test.py"),
    Label("//tools:vv_run.py"),  # 판정 대상 — clean_env·run_command
    Label("//tools:chunk2kg.py"),  # vv_run 이 테스트 케이스 frontmatter 를 그 파서로 읽는다
    Label("//tools:kb_lib.py"),
]

_GEN_SKILLS_SRCS = [
    Label("//tools:gen_skills.py"),
    Label("//tools:doccheck.py"),
    Label("//tools:kb_lib.py"),
    Label("//tools:chunk2kg.py"),  # kb_lib.load_residency 가 PLANES·LEVELS 리터럴 읽기를 여기서 import 한다 (오케스트레이터 판정 2026-09-27)
]

# 게이트 등록부(`GATES`)의 단일 정의 위치 — `kb_lib` 이 적재 시점에 리터럴을 읽어 `*_GATE` 상수를 파생하므로
# `kb_lib.py` 를 `srcs` 로 싣는 타깃은 이 파일을 runfiles 에 둬야 한다. 없으면 적재 시점에 죽는다(의도된 음성 동작).
_GATES_DATA = [Label("//defs:kb.bzl")]

def _with_gates(data):
    """게이트 등록부 리터럴을 runfiles 에 둔다 — 이미 있으면 그대로다.

    `data` 는 라벨 문자열과 `Label` 이 섞이므로 정규화한 문자열로 비교한다. 중복 선언은 Bazel 의 로드 에러다.
    """
    have = [str(Label(d)) for d in data]
    return data + [g for g in _GATES_DATA if str(g) not in have]

_RDF_DEPS = [
    requirement("rdflib"),
    requirement("pyshacl"),
    requirement("owlrl"),
]

def _flag_args(flag, targets):
    if not targets:
        return []
    return [flag] + ["$(rootpaths %s)" % t for t in targets]

def _tool(name):
    """genrule 명령 안의 도구 위치 — `Label` 로 이 모듈 기준으로 푼다 (task 0327 손질 1).

    문자열 `$(location //tools:…)` 는 매크로를 부른 저장소 기준으로 풀려 의존 저장소에서 분석이 실패한다. `str(Label(…))` 은
    canonical 라벨(`@@…//tools:…`)이라 어느 저장소에서 불러도 이 모듈의 도구를 가리킨다. `tools` 목록에도 같은 `Label` 을 준다.
    """
    return "$(location %s)" % Label("//tools:" + name)

# ── 단위 지식 IRI 이름공간 (task 0327 손질 9) ──
# 빌드 설정 `//defs:id_base`(string_flag, 기본값 빈 문자열)의 값을 환경 변수 `KB_ID_BASE` 로 도구에 넘긴다. 값이 비면 도구가
# 자기 기본값(`chunk2kg.ID_BASE_DEFAULT`)을 쓰므로 이름공간 리터럴은 파이썬 한 곳에만 있다. 지식 타깃에는 설정을 **루트 모듈의 것에만** 준다 —
# 이 모듈이 의존일 때 이 모듈 자신의 타깃(`native.repo_name()` 이 비지 않는다)은 받지 않는다. 플래그는 빌드 전체에 하나라서,
# 그러지 않으면 코어의 지식이 의존 저장소의 이름공간으로 다시 이름 붙는다. `defs/kb.bzl` 의 `_id_base_env` 가 규칙 쪽의 같은 규약이다.
_ID_BASE_VAR = Label("//defs:id_base_var")

def _kb_id_base_var_impl(ctx):
    return [platform_common.TemplateVariableInfo({"KB_ID_BASE": ctx.attr._flag[BuildSettingInfo].value})]

kb_id_base_var = rule(
    implementation = _kb_id_base_var_impl,
    doc = "빌드 설정 //defs:id_base 를 Make 변수 $(KB_ID_BASE) 로 노출한다 — genrule·py_test 의 `toolchains` 로 쓴다 (task 0327 손질 9).",
    attrs = {"_flag": attr.label(default = "//defs:id_base", providers = [BuildSettingInfo])},
)

def _id_root():
    return native.repo_name() == ""

def _id_cmd():
    """genrule 명령 앞에 붙는 이름공간 export — 루트 모듈의 타깃만."""
    return "export KB_ID_BASE='$(KB_ID_BASE)'; " if _id_root() else ""

def _id_toolchains():
    """genrule 의 `toolchains` — `$(KB_ID_BASE)` 의 출처. 루트 모듈의 타깃만."""
    return [_ID_BASE_VAR] if _id_root() else []

def kb_tool_binary(**kwargs):
    """도구 바이너리 — py_binary 에 이름공간 환경 변수를 더한다 (task 0327 손질 9). `tools/BUILD.bazel` 이 `py_binary` 로 load 한다.

    도구는 `bazel run` 으로 호출 저장소의 작업 트리를 읽으므로, 지식 타깃과 달리 **어느 저장소의 타깃이든** 설정을 받는다 —
    의존 저장소에서 `bazel run @agentic_knowledge_base//tools:query` 를 돌리면 그 저장소의 이름공간으로 `id:` 를 푼다. genrule 의
    `tools` 로 쓰일 때는 `env` 가 적용되지 않고 genrule 명령의 export 가 그 자리다.
    """
    env = dict(kwargs.pop("env", {}))
    env["KB_ID_BASE"] = "$(KB_ID_BASE)"
    py_binary(
        env = env,
        toolchains = kwargs.pop("toolchains", []) + [_ID_BASE_VAR],
        **kwargs
    )

def _with_id(kwargs):
    """py_test·py_binary 의 kwargs 에 이름공간 환경 변수와 Make 변수의 출처를 더한다 — 루트 모듈의 타깃만."""
    if not _id_root():
        return kwargs
    env = dict(kwargs.pop("env", {}))
    env["KB_ID_BASE"] = "$(KB_ID_BASE)"
    kwargs["env"] = env
    kwargs["toolchains"] = kwargs.pop("toolchains", []) + [_ID_BASE_VAR]
    return kwargs

def kb_gate_test(
        name,
        ontology = [],
        shapes = [],
        odd = [],
        data = [],
        chunk_files = [],
        verify_queries = None,
        reason = False,
        standard_vocab = [],
        residency = None,
        waivers = None,
        gates = None,
        gate_sources = [],
        **kwargs):
    """검사 게이트 테스트 — tools/validate.py 를 지정 그래프들에 대해 돌린다.

    Args:
      name: 테스트 이름.
      ontology: T-Box 모듈 라벨들 (*-ontology, *-rules).
      shapes: SHACL shape 라벨들 (*-shapes).
      odd: ODD 라벨들 (*-odd). 주면 agt:refersTo → ODD 참조 게이트가 켜진다.
      data: A-Box 라벨들 (*-kg, *-space). 통제 어휘 검사 대상.
      verify_queries: verify 질의(`*.rq`) filegroup 라벨 하나 또는 라벨 목록 (`//tools:verify_queries`, 의존 저장소는 `@agentic_knowledge_base//tools:verify_queries`).
        이 저장소 게이트는 공유 묶음에 전용 묶음 `//tools:verify_queries_local` 을 더해 목록으로 준다 (Q235-a).
        주면 안티패턴 질의가 켜진다. 질의가 0개로 풀리면 PASS 가 아니라 CONFIG 다 (task 0327 손질 2).
      chunk_files: 단위 지식 본문 라벨들 (패키지 이름의 filegroup — `//kb/dev` 등). 주면 게이트 `element-drop` 의 frontmatter 키 전수 대조가 켜진다 —
        소비되지 않는 키는 조용히 버려지는 소스 요소다 (현상 P19, 8.21절 G1).
      reason: 추론 모드 (유저 결정 Q174-a). OWL 2 RL 폐포를 한 번 만들어 게이트 `logical-consistency`(추론기의 오류 노드와
        owl:Nothing 소속)와 그 폐포 위의 `shacl` 만 돌린다. 나머지 검사는 추론 없는 게이트 테스트가 이미 돌리므로 그 입력
        (`verify_queries`·`chunk_files`·`residency`·`gates`·`gate_sources`·`standard_vocab`)을 함께 주면 로드 시점에 멈추고,
        `ontology` 는 있어야 한다. 같은 그래프 집합의 두 테스트(`//kg:gate_test`·`//kg:reason_test`)가 나란히 돈다.
      residency: 수준 허용표의 원본 라벨 (//defs:kb.bzl). 주면 게이트 `residency` 와 `token-budget` 이 켜진다 —
        shape 의 plane × level 구간이 그 파일의 `RESIDENCY` 와 같은지, 지식 종류별 본문 토큰 상한이
        `kb_lib.BODY_TOKEN_LIMITS` 와 같은지 본다. 표를 두 곳에 적는 것을 막는다 (M1 단일 정의 위치).
        `token-budget` 은 어휘 파일의 sha256 도 고정값과 대조한다 — 토큰으로 적은 상한은 계수기가 고정되지
        않으면 상한이 아니다 (결정 p1-chunk-unit-is-tokens, ODD id:cond-tokenizer-lock).
      standard_vocab: 등록 표준 어휘 원문 라벨들 (@prov_o//file · @skos//file, MODULE.bazel http_file 해시 고정).
        주면 그 네임스페이스의 용어가 원문에 정의돼 있는지까지 본다 — 접두사만 맞는 오타를 잡는다.
      gates: 게이트 등록부의 원본 라벨 (//defs:kb.bzl). 주면 게이트 `gate-registry` 가 켜진다 — 코드의 태그
        집합이 `GATES`·`TOOL_TAGS` 리터럴과 같은지, 손으로 둔 `*_GATE` 상수가 없는지, 등록된 id 가 코드에
        닿는지 본다. 그래프 없이도 도는 유일한 검사다 (M1 단일 정의 위치, 2026-10-02).
      gate_sources: 게이트 `gate-registry` 가 태그를 훑을 소스 라벨들 (`//tools:tools`).
      waivers: docs/waivers.md 라벨. 주면 게이트 id `shacl`(축 `파일`)로 면제된 파일의 shape 위반은 세지
        않고 `WAIVED [shacl]` 줄로만 남긴다 — 위반의 focus node 를 `agt:assertionLocation` 으로 파일에
        사상해 가른다. shape 를 약화하는 대신 면제를 선언하는 자리가 `waivers.md` 하나다
        (agrtls-practices-review C, `kb_chunk_lint_test` 의 `chunk` 면제와 같은 규약).
      **kwargs: py_test 로 전달.
    """
    if reason:
        overlap = [k for k, v in [("verify_queries", verify_queries), ("chunk_files", chunk_files), ("residency", residency),
                                  ("gates", gates), ("gate_sources", gate_sources), ("standard_vocab", standard_vocab)] if v]
        if overlap or not ontology:
            fail("kb_gate_test(%s): reason = True 는 ontology 가 있어야 하고 %s 를 받지 않는다 — 그 검사는 추론 없는 게이트 테스트가 돌린다" %
                 (name, ", ".join(overlap) or "겹치는 검사의 입력"))
    if type(verify_queries) == "string":
        verify_queries = [verify_queries]
    vocab = Label("@tiktoken_o200k_base//file")  # 게이트 token-budget 의 계수기 해시값 (p1-chunk-unit-is-tokens)
    vocabs = [] if reason else [vocab]  # 추론 모드는 token-budget 을 돌리지 않는다
    graphs = ontology + shapes + odd + data + standard_vocab + chunk_files + vocabs
    args = (
        (["--vocab", "$(rootpath %s)" % vocab] if vocabs else []) +
        _flag_args("--ontology", ontology) +
        _flag_args("--shapes", shapes) +
        _flag_args("--odd", odd) +
        _flag_args("--data", data) +
        _flag_args("--chunk-files", chunk_files) +
        _flag_args("--standard-vocab", standard_vocab) +
        # 질의 filegroup 의 파일 경로를 그대로 넘긴다 — 고정 경로 `tools/verify-queries` 는 의존 저장소의 runfiles 에서 빗나가
        # 질의 0개로 PASS 했다. 0개면 validate 가 CONFIG(종료 2)로 멈춘다 (task 0327 손질 2)
        (["--verify-queries"] + ["$(rootpaths %s)" % q for q in verify_queries] if verify_queries else []) +
        (["--residency", "$(rootpath %s)" % residency] if residency else []) +
        (["--waivers", "$(rootpath %s)" % waivers] if waivers else []) +
        (["--gates", "$(rootpath %s)" % gates] if gates else []) +
        _flag_args("--gate-sources", gate_sources) +
        (["--reason"] if reason else [])
    )
    if verify_queries:
        graphs = graphs + verify_queries
    if waivers:
        graphs = graphs + [waivers]
    if gates:
        graphs = graphs + gate_sources
    # `residency`·`gates` 가 가리키는 파일은 `_GATES_DATA` 가 이미 넣는다 — 두 번 넣으면 data 중복이 로드 에러다.
    # 둘의 값은 구성상 `//defs:kb.bzl` 하나다(수준 허용표·게이트 등록부의 단일 정의 위치가 그 파일이므로) — 다르면 여기서 멈춘다
    for label in [l for l in [residency, gates] if l]:
        if str(Label(label)) != str(_GATES_DATA[0]):
            fail("kb_gate_test(%s): residency·gates 는 %s 하나다 — 단일 정의 위치가 그 파일이다 (받은 값 %s)" %
                 (name, _GATES_DATA[0], label))
    py_test(
        name = name,
        srcs = _VALIDATE_SRCS,
        main = Label("//tools:validate.py"),
        args = args,
        data = _with_gates(graphs),
        deps = _RDF_DEPS,
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

def _kb_owl_catalog_impl(ctx):
    root = ctx.attr.root[OntologyModuleInfo]
    root_files = root.srcs.to_list()
    if len(root_files) != 1:
        fail("%s: 최상위 모듈 %s 은 파일 하나여야 한다 — 표준 도구가 여는 사본이 그 파일이다" % (ctx.label, ctx.attr.root.label))
    iris = [m[OntologyModuleInfo].iri for m in ctx.attr.modules]
    if sorted(iris) != sorted(root.imports):
        fail("%s: modules 의 IRI 가 최상위 모듈의 imports 와 다르다 — modules 에는 PROJECT_IMPORTS 를 준다" % ctx.label)
    d = ctx.label.name
    base = ctx.attr.root.label.package
    catalog = ctx.actions.declare_file(d + "/catalog-v001.xml")
    outs = [catalog, ctx.actions.declare_file(d + "/" + root_files[0].basename)]
    inputs = list(root_files)
    args = ctx.actions.args()
    args.add("--catalog", catalog.dirname)
    args.add("--root", root_files[0])
    for m in ctx.attr.modules:
        info = m[OntologyModuleInfo]
        rel = m.label.package
        if base and rel.startswith(base + "/"):
            rel = rel[len(base) + 1:]
        merged = ctx.actions.declare_file("%s/%s.ttl" % (d, rel.replace("/", "-")))
        outs.append(merged)
        files = sorted(info.srcs.to_list(), key = lambda f: f.path)
        inputs += files
        args.add("--module")
        args.add(info.iri)
        args.add(merged.basename)
        args.add_all(files)
        for imp in info.imports:
            args.add_all("--module-import", [info.iri, imp])
    ctx.actions.run(
        executable = ctx.executable._canonicalize,
        arguments = [args],
        inputs = inputs,
        outputs = outs,
        mnemonic = "KbOwlCatalog",
        progress_message = "OWL 대응표 %s" % ctx.label,
    )
    return [DefaultInfo(files = depset(outs))]

kb_owl_catalog = rule(
    implementation = _kb_owl_catalog_impl,
    doc = """표준 OWL 도구(Protégé·OWL API·ROBOT)용 디렉토리 하나 — 대응표·모듈 합본·최상위 파일 사본 (Q176-a·Q177-c).

    `bazel-bin/<패키지>/<이름>/` 에 OASIS XML Catalog `catalog-v001.xml` 과 모듈마다 합본 TTL 하나, 최상위 파일 사본을 쓴다.
    모듈은 파일 여럿이고 owl:Ontology 선언이 없어서 IRI 하나를 파일 하나에 대응시키는 대응표가 원본 파일을 바로 가리키지
    못하므로, 합본이 그 자리를 맡는다. IRI 는 모듈 BUILD 의 `iri` 를 OntologyModuleInfo 에서 읽으므로 두 번 적지 않는다.
    생성은 `tools/canonicalize.py --catalog` 이고 합본은 정규형이다. 저장 파일은 없다(pe-generated-outputs-stay-in-bazel-out).""",
    attrs = {
        "root": attr.label(providers = [OntologyModuleInfo], mandatory = True, doc = "최상위 모듈 — owl:imports 를 담은 파일 하나"),
        "modules": attr.label_list(providers = [OntologyModuleInfo], mandatory = True, doc = "대응표에 올릴 모듈 — 최상위 모듈의 imports 와 같은 집합"),
        "_canonicalize": attr.label(default = Label("//tools:canonicalize"), executable = True, cfg = "exec"),
    },
)

def _kb_module_terms_impl(ctx):
    out = ctx.actions.declare_file(ctx.attr.out)
    inputs = []
    args = ctx.actions.args()
    args.add("--terms", out)
    for m in ctx.attr.modules:
        info = m[OntologyModuleInfo]
        files = sorted(info.srcs.to_list(), key = lambda f: f.path)
        inputs += files
        args.add("--terms-module")
        args.add(info.iri)
        args.add_all(files)
    ctx.actions.run(
        executable = ctx.executable._canonicalize,
        arguments = [args],
        inputs = inputs,
        outputs = [out],
        mnemonic = "KbModuleTerms",
        progress_message = "용어별 모듈 정보 %s" % ctx.label,
    )
    return [DefaultInfo(files = depset([out]), runfiles = ctx.runfiles(files = [out]))]

kb_module_terms = rule(
    implementation = _kb_module_terms_impl,
    doc = """용어별 모듈 정보 그래프 — 모듈 파일에서 타입이 선언된 agt: 용어마다 `<용어> rdfs:isDefinedBy <모듈 IRI>` (Q231-a).

    모듈 = 디렉토리라는 구조는 BUILD 의 `iri` 에만 있고 그래프에는 없어서, "같은 모듈" 을 묻는 질의(CQ-30 homonym)가 판별할
    자리를 갖지 못했다. IRI 와 원본 파일은 OntologyModuleInfo 에서 읽으므로 두 번 적지 않는다. 생성은 `tools/canonicalize.py --terms`
    이고 출력은 정규형이다. 한 용어가 두 모듈에서 타입을 선언받으면 빌드가 실패한다. 저장 파일은 없다(pe-generated-outputs-stay-in-bazel-out).
    모듈 정보가 빠진 agt: 용어는 verify 질의 `term-without-module` 이 게이트에서 잡는다.""",
    attrs = {
        "modules": attr.label_list(providers = [OntologyModuleInfo], mandatory = True, doc = "용어를 모을 모듈 — 최상위 모듈의 imports 와 같은 집합"),
        "out": attr.string(mandatory = True, doc = "출력 파일 이름 — union 그래프 경로(kb_lib.UNION_GRAPH_PATHS)와 같아야 한다"),
        "_canonicalize": attr.label(default = Label("//tools:canonicalize"), executable = True, cfg = "exec"),
    },
)

def kb_taxonomy(name, ontology, out = "taxonomy.yml"):
    """related/condition 온톨로지에서 OpenODD 택소노미(속성 범주)를 생성한다 (부록 E.4)."""
    native.genrule(
        name = name,
        srcs = ontology,
        outs = [out],
        cmd = _id_cmd() + _tool("taxonomy") + " --out $@ $(SRCS)",
        tools = [Label("//tools:taxonomy")],
        toolchains = _id_toolchains(),  # $(KB_ID_BASE) 의 출처 (task 0327 손질 9)
    )

def kb_odd_kg(name, src, taxonomy, out):
    """OpenODD 문서(YAML)에서 ODD 그래프(-odd.ttl)를 생성한다 (3.2절, 부록 E.4).

    원본은 YAML이고 TTL은 생성물이다. 속성 범주가 택소노미 밖이거나 판정 방법 없는
    조건이 있으면 생성이 실패한다 — ODD 게이트의 앞 절반이 여기다.
    """
    native.genrule(
        name = name,
        srcs = [src, taxonomy],
        outs = [out],
        cmd = _id_cmd() + _tool("odd2kg") + " --taxonomy $(location %s) --out $@ $(location %s)" % (taxonomy, src),
        tools = [Label("//tools:odd2kg")],
        toolchains = _id_toolchains(),  # $(KB_ID_BASE) 의 출처 (task 0327 손질 9)
    )

def kb_cq_report(name, data, queries, out = "cq.md"):
    """역량 질문 질의를 전부 돌려 뷰 cq.md 를 생성한다 (docs/competency-questions.md).

    게이트가 아니라 보고다. 행 수와 상위 행의 라벨만 낸다 — 라벨이 인터페이스다.
    """
    native.genrule(
        name = name,
        srcs = data + [queries],
        outs = [out],
        cmd = _id_cmd() + _tool("query") + " --report $@ --queries $(execpaths %s) --ttl %s" % (queries, " ".join(["$(execpaths %s)" % d for d in data])),
        tools = [Label("//tools:query")],
        toolchains = _id_toolchains(),  # $(KB_ID_BASE) 의 출처 (task 0327 손질 9)
    )

def kb_metrics(name, data, notes = None, bodies = [], spaces = [], out = "metrics.md"):
    """그래프(-kg)에서 코어 지표 metrics.md를 생성한다 (4.13절, 14.1절 통과 조건 세 축의 대리).

    notes·bodies를 주면 확정 문장 커버리지(1단계 의미 보존 대리)도 계산한다.
    spaces 는 설계 공간 그래프(//space:design_space)다 — 그래프 union 에 섞지 않고 연결 성분의 후보 링크와 결정 완결률의
    후보 결정에만 쓴다 (유저 결정 Q60-a).
    지식 종류 순서·수준 순서·수준 허용표는 //defs:kb.bzl 에서 읽는다 — 표의 단일 정의 위치가 거기다 (M1 단일 정의 위치).
    """
    residency = Label("//defs:kb.bzl")
    # 7단계 변이 검출률의 입력 — 변이(음성) 고정물과 기대 FAIL 은 시험 정의 자체에서 읽는다 (유저 결정 2026-10-04). 호출부를 고치지 않도록 고정으로 더한다
    mutations = [Label("//defs/tests:BUILD.bazel"), Label("//defs/tests:norm_fixture_test.py")]
    extra = ((" --notes $(location %s)" % notes) if notes else "") + ((" --bodies " + " ".join(["$(execpaths %s)" % b for b in bodies])) if bodies else "")
    extra += " --mutations " + " ".join(["$(location %s)" % m for m in mutations])
    extra += (" --spaces " + " ".join(["$(execpaths %s)" % s for s in spaces])) if spaces else ""
    native.genrule(
        name = name,
        srcs = data + ([notes] if notes else []) + bodies + spaces + [residency] + mutations,
        outs = [out],
        cmd = _id_cmd() + _tool("metrics") + " --out $@ --residency $(location %s) %s%s" % (residency, " ".join(["$(execpaths %s)" % d for d in data]), extra),
        tools = [Label("//tools:metrics")],
        toolchains = _id_toolchains(),  # $(KB_ID_BASE) 의 출처 (task 0327 손질 9)
    )

def kb_consistency(name, bodies, glossary = None, waivers = None, theta = "0.5", out = "consistency.md"):
    """단위 지식 파일에서 정합성 보고 consistency.md 를 생성한다 (p4-redundancy-as-safety-margin).

    중복(정확·근사 후보)·coUpdatesWith 묶임과 응집 저하·결론 라벨 형식·용어집 옛 표기. 게이트가 아니라 뷰다 —
    병합·묶기·유지 판정은 재검증 시점에 사람/승인된 판정자가 한다.
    보고는 커밋마다 생성돼야 하므로(docs/rules.md) build_test 로 감싸 `bazel test //...` 가 곧 생성이 되게 한다.
    waivers 를 주면(docs/waivers.md, agrtls-practices-review C) 게이트 id `term-drift` 의 면제 파일을 집계에서 빼되 목록에 남긴다.
    consistency.py 는 chunk2kg.parse_chunk 로 bodies 를 읽으므로 PLANES·LEVELS·STATES 값 어휘의 원본 //defs:kb.bzl 을
    액션 입력으로 주고 경로를 명시로 넘긴다(M1 단일 정의 위치, 2026-09-26 — 오케스트레이터 판정 2026-09-27: 폴백 없이,
    없으면 죽는다). 호출부(kb/BUILD.bazel)를 고치지 않도록 매크로 안에서 고정으로 더한다.
    """
    residency = Label("//defs:kb.bzl")
    extra = ((" --glossary $(location %s)" % glossary) if glossary else "") + ((" --waivers $(location %s)" % waivers) if waivers else "")
    native.genrule(
        name = name,
        srcs = bodies + ([glossary] if glossary else []) + ([waivers] if waivers else []) + [residency],
        outs = [out],
        cmd = _id_cmd() + _tool("consistency") + " --out $@ --theta %s --residency $(location %s)%s %s" % (
            theta, residency, extra, " ".join(["$(execpaths %s)" % b for b in bodies])
        ),
        tools = [Label("//tools:consistency")],
        toolchains = _id_toolchains(),  # $(KB_ID_BASE) 의 출처 (task 0327 손질 9)
    )
    build_test(
        name = name + "_build_test",
        targets = [":" + name],
        size = "small",
    )

def kb_community(name, data, out = "communities.md"):
    """그래프(-kg)의 링크 군집에서 communities.md 를 생성한다 (p4-community-detection-proposes-composites).

    같은 plane·level 안의 군집은 복합체 후보, plane·level 을 넘는 군집은 relatedTo 링크 후보 — 판정란은 비어 있고
    채택(복합체 선언)·묶기·기각은 사람이 한다. 뷰이고 게이트가 아니며 생성물은 bazel-bin 에만 있다.
    """
    native.genrule(
        name = name,
        srcs = data,
        outs = [out],
        cmd = _id_cmd() + _tool("community") + " --out $@ %s" % " ".join(["$(execpaths %s)" % d for d in data]),
        tools = [Label("//tools:community")],
        toolchains = _id_toolchains(),  # $(KB_ID_BASE) 의 출처 (task 0327 손질 9)
    )

def kb_open_questions(name, data, bodies = [], spaces = [], out = "open.md"):
    """설계 공간과 head 그래프의 선택 슬롯 `미확정:` 에서 미결 집계 뷰 open.md 를 생성한다 (p4-three-empty-values).

    공간(`agt:Space`)마다 제목 · status · 변수 · 후보 state 별 수 · 그 공간을 가리키는 슬롯의 단위 지식을 내고, 공간을 가리키지 않는
    슬롯은 질문 · 단위 지식(라벨·IRI) · plane/level · 상세 문서로 낸다. 상세 다섯 절은 설계 공간에 있다(유저 결정 Q54-a). 이 뷰가
    미결 목록의 유일한 자리이고 손 색인을 대체한다(지시 0095). 뷰이고 게이트가 아니며 생성물은 bazel-bin 에만 있다 (STYLEGUIDE §6).

    Args:
      name: 타깃 이름.
      data: 그래프 라벨들 — head(:chunks_kg) 가 있어야 슬롯 표지를 읽는다.
      bodies: 단위 지식 파일 라벨들 (filegroup 가능). 질문 문장이 여기서 나온다.
      spaces: 설계 공간 그래프 라벨들 (//space:design_space).
      out: 생성할 파일명.
    """
    extra = (" --spaces " + " ".join(["$(execpaths %s)" % s for s in spaces])) if spaces else ""
    extra += (" --bodies " + " ".join(["$(execpaths %s)" % b for b in bodies])) if bodies else ""
    native.genrule(
        name = name,
        srcs = data + spaces + bodies,
        outs = [out],
        cmd = _id_cmd() + _tool("open_questions") + " --out $@ %s%s" % (" ".join(["$(execpaths %s)" % d for d in data]), extra),
        tools = [Label("//tools:open_questions")],
        toolchains = _id_toolchains(),  # $(KB_ID_BASE) 의 출처 (task 0327 손질 9)
    )

def kb_belief_calibration(name, records, data, out = "belief-calibration.md"):
    """사람 정답 라벨 표본에서 믿음 정도 계산 규칙의 보정을 재는 뷰 belief-calibration.md 를 생성한다 (합격 기준
    belief-calibrated-against-human-labels, 유저 결정 Q181-a).

    규칙마다 Brier 점수와 기저율 Brier, 구간별 정확 이항 구간을 내고 술어 1·2를 판정한다. 술어 3(게이트 belief-consistency)은
    판정하지 않는다. 뷰이고 게이트가 아니며 생성물은 bazel-bin 에만 있다 (STYLEGUIDE §6).

    Args:
      name: 타깃 이름.
      records: 관측 기록 라벨들 (//kb/vv/run) — `label-*.md` 가 라벨 표, `judge-*.md` 가 판정 로그다.
      data: 그래프 라벨들 — head(:chunks_kg, specializationOf 사슬)와 참조(:references_kg, agt:DegreeOfBelief).
      out: 생성할 파일명.
    """
    native.genrule(
        name = name,
        srcs = records + data,
        outs = [out],
        cmd = _id_cmd() + _tool("belief_calibration") + " --out $@ --records %s --graphs %s" % (
            " ".join(["$(execpaths %s)" % r for r in records]),
            " ".join(["$(execpaths %s)" % d for d in data]),
        ),
        tools = [Label("//tools:belief_calibration")],
        toolchains = _id_toolchains(),  # $(KB_ID_BASE) 의 출처 (task 0327 손질 9)
    )

def kb_link_candidates(name, data, k = 7, min_shared = 3, coedit = [], out = "link-candidates.md"):
    """그래프(-kg)의 체계 안 증거에서 복원 후보 뷰 link-candidates.md 를 생성한다 (로드맵 8단계 복원, p10-link-by-construction).

    frontmatter 링크가 없는 살아 있는 단위 지식 쌍에 대해 본문 인용(agt:cites)·테스트 공동 커버(같은 V&V 단위 지식의 verifies)·개념 공유
    (agt:usesConcept 교집합 ≥ min_shared)를 근거로 후보를 내고, TIM 허용 칸(kb_lib.TIM_CELLS)과 defs/kb.bzl 의 단방향 규칙으로 걸러
    앵커당 k 개 이하로 낸다. 판정란은 비어 있고 확정은 사람이 앵커 단위 지식의 frontmatter(링크 키 + restored:)에 적는다
    (p10-candidate-and-confirmed-link · p10-restored-link-marking). 뷰이고 게이트가 아니며 생성물은 bazel-bin 에만 있다.

    Args:
      name: 타깃 이름.
      data: 그래프 라벨들 — head(:chunks_kg) · 참조(:references_kg) · 손으로 쓴 그래프(:kg, 복합체 형제 판정).
      k: 앵커(주어)당 후보 상한 (로드맵 입력표 k ≤ 7).
      min_shared: 개념 공유 후보의 교집합 하한.
      coedit: 동시 편집 관측이 든 파일 라벨들 (//kb/dev/memory:memory). 이름이 obs-coedit- 인 가장 늦은 관측 하나만 읽는다 —
        git 은 밀폐 빌드 밖이라 읽지 않는다 (p10-co-edit-evidence-from-small-commits).
      out: 생성할 파일명.
    """
    coedit_arg = (" --coedit " + " ".join(["$(execpaths %s)" % c for c in coedit]) + " --") if coedit else ""
    native.genrule(
        name = name,
        srcs = data + coedit,
        outs = [out],
        cmd = _id_cmd() + _tool("link") + " --out $@ --k %d --min-shared %d%s %s" % (k, min_shared, coedit_arg, " ".join(["$(execpaths %s)" % d for d in data])),
        tools = [Label("//tools:link")],
        toolchains = _id_toolchains(),  # $(KB_ID_BASE) 의 출처 (task 0327 손질 9)
    )

def kb_weave(name, kind, data, bodies = [], spaces = [], questions = [], out = None):
    """그래프(와 단위 지식 본문)에서 문서 뷰를 생성한다 (4.6절 weave, method §9, p12-documents-are-generated).

    kind 는 adr(결정 기록의 ADR — bodies 필요) · requirements(요구 색인) · changelog(supersedes 이력) · audit(감사 보고서 —
    그래프와 관측만으로, bodies 에 //kb/vv·//kb/dev; 로드맵 8단계 audit-self-sufficiency) · questions(질문 반영처 — 질문지의 질문마다
    그 답을 인용한 결정·설계 공간·단위 지식과 유저 결정 증거, questions 에 //harness:records; 유저 답 Q188-a) 중 하나다.
    생성물마다 머리에 생성 시각(UTC)과 질의를 적는다. 뷰이고 게이트가 아니며 생성물은 bazel-bin 에만 있다 —
    소스 트리에 같은 이름의 파일을 두지 않는다 (STYLEGUIDE §6).

    Args:
      name: 타깃 이름.
      kind: adr | requirements | changelog | audit | questions.
      data: 그래프 라벨들 (-kg · -odd · 온톨로지 모듈) — query·metrics 와 같은 union.
      bodies: 단위 지식 파일 라벨들 (filegroup 가능). adr 의 결론·근거·대안 본문, audit 의 관측(실행 기록·가정 판정) 본문.
      spaces: 설계 공간 그래프 라벨들 (//space:design_space). union 에 섞지 않고 audit 의 증거 극성 절에만 쓴다 (유저 답 Q117-a).
      questions: 질문지 라벨들 (//harness:records). questions 가 harness/user/ 의 질문지와 옛 질문지만 골라 읽는다 (유저 답 Q188-a).
      out: 생성할 파일명 (기본 <kind>.md).
    """
    if kind not in ["adr", "requirements", "changelog", "audit", "questions"]:
        fail("%s: kind 는 adr | requirements | changelog | audit | questions 중 하나다 — 실제 %r" % (name, kind))
    out = out or kind + ".md"
    # bodies 가 있을 때만 weave.py 가 chunk2kg.parse_chunk 를 부른다 — 그때만 PLANES·LEVELS·STATES 원본(//defs:kb.bzl)이
    # 액션 입력으로 있어야 한다(M1 단일 정의 위치 — 오케스트레이터 판정 2026-09-27: 폴백 없이, 없으면 죽는다).
    residency = [Label("//defs:kb.bzl")] if bodies else []
    extra = ((" --bodies " + " ".join(["$(execpaths %s)" % b for b in bodies])
              + " --residency $(location %s)" % residency[0]) if bodies else "")
    extra += (" --spaces " + " ".join(["$(execpaths %s)" % s for s in spaces])) if spaces else ""
    extra += (" --questions " + " ".join(["$(execpaths %s)" % q for q in questions])) if questions else ""
    native.genrule(
        name = name,
        srcs = data + bodies + spaces + questions + residency,
        outs = [out],
        cmd = _id_cmd() + _tool("weave") + " --kind %s --out $@ %s%s" % (kind, " ".join(["$(execpaths %s)" % d for d in data]), extra),
        tools = [Label("//tools:weave")],
        toolchains = _id_toolchains(),  # $(KB_ID_BASE) 의 출처 (task 0327 손질 9)
    )

def kb_skills_drift_test(name, skills, docs, tools = Label("//tools"), **kwargs):
    """생성 skill 드리프트 가드 — tools/gen_skills.py --check 로 트리의 .claude/skills/*/SKILL.md 를 재생성과 비교한다.

    원본은 도구 docstring 과 kb_lib.SKILLS, skill 은 커밋되는 뷰다 (BUILD 와 같은 이유 — 도구가 없어도 skill 이 읽혀야 한다).
    docstring·SKILLS 를 고치고 생성을 안 돌린 경우와 손으로 쓴 skill(이중 원본)을 FAIL [skills-drift] 로 잡는다.

    Args:
      name: 테스트 이름.
      skills: 트리의 skill 파일 라벨 (filegroup — .claude/skills/**/SKILL.md).
      docs: 원본 절 앵커의 실재를 판정할 문서 라벨들 (//docs:docs).
      tools: 도구 소스·BUILD 의 filegroup (docstring 과 py_binary 목록의 원본).
      **kwargs: py_test 로 전달.
    """
    py_test(
        name = name,
        srcs = _GEN_SKILLS_SRCS,
        main = Label("//tools:gen_skills.py"),
        args = ["--check", "--root", "."],
        data = _with_gates([skills, tools] + docs),
        deps = [requirement("rdflib")],  # kb_lib(SKILLS 표의 단일 정의 위치)가 요구
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

_GEN_NORMS_SRCS = [
    Label("//tools:gen_norms.py"),
    Label("//tools:kb_lib.py"),
    Label("//tools:chunk2kg.py"),  # 절 키의 판정(parse_norm_items)과 frontmatter 파서의 단일 정의 위치
]

def kb_norms_drift_test(name, docs, data = [], args = [], **kwargs):
    """규범 문서 드리프트 가드 — tools/gen_norms.py --check 로 트리의 생성 규범 문서를 재생성과 비교한다.

    원본은 절 항목(`kb/dev/norm/<stem>/`)과 결정의 규약(`conventions.md`)이고 문서는 커밋되는 뷰다 (결정
    p12-norm-documents-from-section-chunks — 생성 트리 파일 표의 셋째 행). //:skills_drift_test·//:build_drift_test 와 같은 형이다.
    원본을 고치고 생성을 안 돌린 경우와 문서를 손으로 고친 경우를 FAIL [norms-drift] 로, 고아 줄·한 문서 안의 이중 소비·강도 없는 줄을
    FAIL [gen-norms] 로 잡는다. 문서 목록의 단일 정의 위치는 //defs:kb.bzl 의 NORM_DOCS 이고 그 파일은 `_with_gates` 가
    runfiles 에 둔다. 문서가 0개여도 고아 줄 검사는 돈다 — 대상 0 은 PASS 다(생성기, SKIP 아님).

    Args:
      name: 테스트 이름.
      docs: 비교할 생성 문서의 소스 파일 라벨들 (`norm_doc_labels()` — 비어 있어도 된다).
      data: 생성의 입력 — 절 항목과 결정 묶음(//kb/dev)과 그 밖에 생성기가 읽는 파일.
      args: 추가 인자 (고정물 시험이 --root · --norm-docs 를 준다). 없으면 `--root .` 이다.
      **kwargs: py_test 로 전달.
    """
    py_test(
        name = name,
        srcs = _GEN_NORMS_SRCS,
        main = Label("//tools:gen_norms.py"),
        args = ["--check"] + (args or ["--root", "."]),
        data = _with_gates(data + docs),
        deps = [requirement("rdflib")],  # kb_lib(생성 문서 규약 G1~G18 의 단일 정의 위치)가 요구
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

def kb_norms_fixture_test(name, src, case, fixture, **kwargs):
    """규범 문서 생성기의 고정물 시험 — 작은 가짜 norm 트리 하나로 양성(바이트 고정)과 음성(고아 줄·이중 소비·강도 없음)을 본다.

    `kb_runner_env_test` 처럼 검사 대상이 도구 자신의 동작이다. 음성 사례는 고정물을 TEST_TMPDIR 에 복사해 한 곳만 바꾸므로
    고정물은 언제나 양성이다. 판정의 기대(종료 코드·문구)는 `src` 의 EXPECT 표가 정한다.

    Args:
      name: 테스트 이름.
      src: 시험 소스 (호출 패키지의 `norm_fixture_test.py`).
      case: ok | orphan | double | weak | numbered | writer.
      fixture: 고정물 트리의 filegroup.
      **kwargs: py_test 로 전달.
    """
    py_test(
        name = name,
        srcs = [src] + _GEN_NORMS_SRCS + [Label("//tools:validate.py")],  # writer 사례가 validate.check_writer 를 부른다
        main = src,
        args = ["--case", case],
        data = _with_gates([fixture, Label("//kg:kg")]),  # writer 사례의 카탈로그 kg/catalog-kg.ttl
        deps = [requirement("rdflib")],
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

_CASE_GEN_SRCS = [
    Label("//tools:case_gen.py"),
    Label("//tools:vv_run.py"),  # 생성 테스트 케이스를 실행기의 파서(case_spec·check_case)로 되읽는다 — 실행기가 읽는 꼴이 출력 꼴이다
    Label("//tools:kb_lib.py"),
    Label("//tools:chunk2kg.py"),  # 시나리오·테스트 케이스 frontmatter 의 파서 parse_chunk 와 PLANES·LEVELS 리터럴 읽기
]

_CASE_GEN_DEPS = [
    requirement("pyyaml"),  # 시나리오의 입력 펜스·ODD 문서·생성 테스트 케이스의 펜스
    requirement("rdflib"),  # kb_lib 이 요구
]

def kb_case_drift_test(name, scenarios = [], cases = "kb/vv/case", data = [], all_generated = False, **kwargs):
    """테스트 케이스 드리프트 가드 — tools/case_gen.py --check 로 트리의 테스트 케이스를 논리 시나리오의 생성 결과와 비교한다.

    결정 p8-case-generation: concrete 테스트 케이스는 사람이 쓰지 않고 `keep`+`cover` 에서 생성한다. 시나리오가 원본이고 테스트 케이스는
    생성물이다 — 시나리오를 고치고 반영을 안 한 경우·생성 테스트 케이스를 손으로 고친 경우·시나리오가 더는 내지 않는 테스트 케이스를
    FAIL [case-drift] 로, 입력 위반(표본 근거 없는 테스트 케이스 등)을 FAIL [case-gen] 으로 잡는다. //:norms_drift_test 와 같은 형이다.
    대상은 `scenarios` 의 명시 목록이다 — 목록이 비면 대상 0 이고 PASS 다(생성기, SKIP 아님). vnv 가 생성 테스트 케이스를 반영한
    뒤 시나리오를 목록에 더해 대상을 켠다. `all_generated` 는 테스트 케이스 디렉토리 전체가 생성기의 것인지(수기 테스트 케이스 0)도 본다.

    Args:
      name: 테스트 이름.
      scenarios: 입력 시나리오 자극 단위 지식(logical, `keep`·`cover` 펜스)의 라벨들 — 비어 있어도 된다.
      cases: 비교할 테스트 케이스 디렉토리 (--root 기준 경로 문자열).
      data: 비교 대상 테스트 케이스·관측 재현의 실행 기록·ODD 문서처럼 생성기가 읽는 파일의 라벨들.
      all_generated: True 면 테스트 케이스 디렉토리의 모든 테스트 케이스가 `process:case_gen` 의 것이어야 한다.
      **kwargs: py_test 로 전달.
    """
    py_test(
        name = name,
        srcs = _CASE_GEN_SRCS,
        main = Label("//tools:case_gen.py"),
        args = ["--check", "--root", ".", "--cases", cases] +
               [a for s in scenarios for a in ["--scenario", "$(rootpath %s)" % s]] +
               (["--all-generated"] if all_generated else []),
        data = _with_gates(data + scenarios),
        deps = _CASE_GEN_DEPS,
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

def kb_case_gen_fixture_test(name, src, case, fixture, **kwargs):
    """테스트 케이스 생성기의 고정물 시험 — 작은 가짜 V&V 트리 하나로 양성(바이트 고정)과 음성(표본 근거 없음 · 드리프트)을 본다.

    `kb_norms_fixture_test` 와 같은 형이다. 음성 사례는 고정물을 TEST_TMPDIR 에 복사해 한 곳만 바꾸므로 고정물은 언제나 양성이다.
    판정의 기대(종료 코드·문구)는 `src` 가 정한다.

    Args:
      name: 테스트 이름.
      src: 시험 소스 (호출 패키지의 `case_gen_fixture_test.py`).
      case: 사례 이름 — `src` 의 docstring 이 목록이다.
      fixture: 고정물 트리의 filegroup.
      **kwargs: py_test 로 전달.
    """
    py_test(
        name = name,
        srcs = [src] + _CASE_GEN_SRCS,
        main = src,
        args = ["--case", case],
        data = _with_gates([fixture]),
        deps = _CASE_GEN_DEPS,
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

_VV_RUN_FIXTURE_SRCS = [
    Label("//tools:vv_run.py"),  # 시험 대상 — 테스트 케이스·검증기의 실행 명령을 같은 규칙으로 돈다
    Label("//tools:kb_lib.py"),
    Label("//tools:chunk2kg.py"),  # 항목 frontmatter 의 파서이자 고정물 명령이 부르는 읽기 전용 검증기(`--help`)
    Label("//tools:run_evidence.py"),  # 실행 기록의 테스트 케이스 표 읽기(run_rows)가 검증기 행을 테스트 케이스로 읽지 않는지 본다
]

def kb_vv_run_fixture_test(name, src, case, fixture, **kwargs):
    """V&V 실행기의 고정물 시험 — 작은 가짜 V&V 트리 하나로 검증기의 실행 명령이 테스트 케이스와 같은 규칙으로 도는지 본다 (유저 답 Q29-a).

    `kb_case_gen_fixture_test` 와 같은 형이다. 고정물을 TEST_TMPDIR 에 복사하고 `tools/` 를 runfiles 의 도구로 이어 실행기
    `main()` 을 부른다. 고정물의 명령은 읽기 전용 검증기의 도움말이라 bazel 을 중첩하지 않는다. 판정의 기대는 `src` 가 정한다.

    Args:
      name: 테스트 이름.
      src: 시험 소스 (호출 패키지의 `vv_run_fixture_test.py`).
      case: 사례 이름 — `src` 의 docstring 이 목록이다.
      fixture: 고정물 트리의 filegroup.
      **kwargs: py_test 로 전달.
    """
    py_test(
        name = name,
        srcs = [src] + _VV_RUN_FIXTURE_SRCS,
        main = src,
        args = ["--case", case],
        data = _with_gates([fixture]),
        # 고정물 명령은 테스트 케이스가 부르는 그대로 하위 프로세스로 돈다 — kb_runner_env_test 와 같은 조건이다. 호스트 환경을
        # 물려받지 않는다: `python3 ` 명령은 vv_run 이 자기 밀폐 해석기와 pip 폐포로 바꿔 돌린다(vv_run.verifier_env)
        deps = [
            requirement("rdflib"),  # kb_lib 이 요구
            requirement("pyyaml"),  # vv_run 이 항목 본문의 `yaml` 펜스를 읽는다
        ],
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

_REVALIDATE_FIXTURE_SRCS = [
    Label("//tools:revalidate.py"),  # 시험 대상 — 스냅숏 둘을 비교한다 (유저 답 Q38-c)
    Label("//tools:kb_lib.py"),
    Label("//tools:chunk2kg.py"),  # frontmatter 파서 · 링크 IRI(link_hash) 의 단일 정의 위치
    Label("//tools:gen_build.py"),  # revalidate 가 git 꼴에서 타깃 라벨 사상을 읽는다 — 스냅숏 꼴은 부르지 않는다
]

def kb_revalidate_fixture_test(name, src, case, fixture, **kwargs):
    """재검증 대상의 스냅숏 비교 고정물 시험 — 합성 변이 쌍 하나로 git·bazel 없이 링크 개체가 suspect 로 서는지 본다 (유저 답 Q38-c).

    Args:
      name: 테스트 이름.
      src: 시험 소스 (호출 패키지의 `revalidate_fixture_test.py`).
      case: 사례 이름 — `src` 의 docstring 이 목록이다.
      fixture: 고정물 스냅숏의 filegroup.
      **kwargs: py_test 로 전달.
    """
    py_test(
        name = name,
        srcs = [src] + _REVALIDATE_FIXTURE_SRCS,
        main = src,
        args = ["--case", case],
        data = _with_gates([fixture]),
        deps = [requirement("rdflib")],  # kb_lib 이 요구
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

_ROUND_FIXTURE_SRCS = [
    Label("//tools:vv_run.py"),  # 시험 대상 — `--round` 의 라운드 기록과 허용 목록의 스냅숏 꼴
    Label("//tools:weave.py"),  # 시험 대상 — audit 라운드 절이 기록으로 구간을 자른다
    Label("//tools:kb_lib.py"),
    Label("//tools:chunk2kg.py"),
]

def kb_round_fixture_test(name, src, case, data = [], **kwargs):
    """검증 라운드 기록의 고정물 시험 — `vv_run --round` · verify 질의 · audit 라운드 절을 임시 트리와 최소 그래프로 본다 (유저 답 Q39-c).

    Args:
      name: 테스트 이름.
      src: 시험 소스 (호출 패키지의 `round_fixture_test.py`).
      case: 사례 이름 — `src` 의 docstring 이 목록이다.
      data: 시험이 읽는 파일 — verify 질의와 종료 사유 온톨로지 모듈.
      **kwargs: py_test 로 전달.
    """
    py_test(
        name = name,
        srcs = [src] + _ROUND_FIXTURE_SRCS,
        main = src,
        args = ["--case", case],
        data = _with_gates(data),
        deps = [
            requirement("rdflib"),  # 질의 실행과 kb_lib
            requirement("pyyaml"),  # vv_run 이 항목 본문의 `yaml` 펜스를 읽는다
        ],
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

_GEN_BUILD_SRCS = [
    Label("//tools:gen_build.py"),
    Label("//tools:chunk2kg.py"),  # gen_build 가 parse_chunk 로 frontmatter 를 읽는다
]

def kb_build_drift_test(name, builds, data = [], **kwargs):
    """BUILD 드리프트 가드 — tools/gen_build.py --check 로 트리의 생성 BUILD 를 재생성과 비교한다 (p12-generated-lists-with-drift-check).

    frontmatter 가 원본이고 BUILD 는 뷰다. 단위 지식을 고치고 생성을 안 돌린 경우와 생성 BUILD 를 손으로 고친 경우를
    FAIL [build-drift] 로 잡는다. //:skills_drift_test·//:extract_drift_test 와 같은 형이다. 게이트는 이 매크로로만
    선언한다 (STYLEGUIDE §6, pe-knowledge-files-are-gate-inputs) — 최상위 BUILD 가 py_test 를 직접 쓰던 자리를 대신한다.
    PLANES·LEVELS·STATES 값 어휘의 원본 //defs:kb.bzl 은 `_with_gates` 가 runfiles 에 넣는다 — gen_build 가 parse_chunk
    를 통해 그것을 읽는다(--residency).

    Args:
      name: 테스트 이름.
      builds: 비교할 생성 BUILD 파일의 라벨들 (각 패키지의 `exports_files(["BUILD.bazel"])`).
      data: 생성의 입력 — 단위 지식 본문 묶음·온톨로지 모듈 목록 등 gen_build 가 읽는 파일의 라벨들.
      **kwargs: py_test 로 전달.
    """
    py_test(
        name = name,
        srcs = _GEN_BUILD_SRCS,
        main = Label("//tools:gen_build.py"),
        args = ["--check", "--root", "."],
        data = _with_gates(data + builds),
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

def kb_gate_input_test(name, **kwargs):
    """게이트 입력 가드 — tools/gen_build.py --gate-inputs 로 kb/ 의 지식 파일이 소유 패키지의 BUILD 에 담겼는지 본다.

    결정 pe-knowledge-files-are-gate-inputs: 어느 filegroup 에도 들지 않은 지식 파일은 어떤 게이트도 보지 않는다
    (유저 답 Q80-a, 2026-10-15). 찾는 것이 **선언되지 않은** 파일이라 선언된 입력만 있는 runfiles 로는 판정할 수 없다.
    그래서 입력 defs/kb.bzl 의 심볼릭 링크를 따라 소스 트리를 걷고, 입력 해시로는 새 파일을 알 수 없으므로 캐시하지
    않는다(`external`). 게이트 id 는 `gate-input` 이다.

    Args:
      name: 테스트 이름.
      **kwargs: py_test 로 전달.
    """
    py_test(
        name = name,
        srcs = _GEN_BUILD_SRCS,
        main = Label("//tools:gen_build.py"),
        args = ["--gate-inputs", "--root", "."],
        data = _with_gates([]),
        size = kwargs.pop("size", "small"),
        tags = kwargs.pop("tags", []) + ["external"],
        **_with_id(kwargs)
    )

def kb_extract_drift_test(name, source, chunks, registry, tools = Label("//tools"), **kwargs):
    """추출 드리프트 가드 — tools/extract.py --check 로 트리의 생성 단위 지식·등록부를 재추출과 비교한다.

    코드가 원본이고 단위 지식은 생성물이다 (p7-code-extraction-direction). 소스를 고치고 추출을 안 돌린 경우와 생성 단위 지식을
    손으로 고친 경우를 FAIL [extract-drift] 로 잡는다. //:build_drift_test·//:skills_drift_test 와 같은 형이다.
    추출 대상 목록(EXTRACTED_QUERY_DIRS·EXTRACTED_STARLARK)의 단일 정의 위치 //defs:kb.bzl 을 --residency 로 준다
    (M1, load_residency 와 같은 해법, 2026-10-01) — 샌드박스에 그 파일이 있어야 extract.py 가 읽는다.

    Args:
      name: 테스트 이름.
      source: 추출할 소스 파일의 저장소 상대 경로 (문자열).
      chunks: 생성 단위 지식 묶음의 라벨 (filegroup — //kb/dev/artifact/<모듈>, 이름이 디렉토리 이름이다).
      registry: 등록부 사이드카의 라벨 (<소스>.chunks.yml).
      tools: 도구 소스의 filegroup — 소스 파일 자신이 여기 있어야 추출이 읽는다.
      **kwargs: py_test 로 전달.
    """
    residency = Label("//defs:kb.bzl")  # EXTRACTED_SOURCES 리터럴의 단일 정의 위치
    py_test(
        name = name,
        srcs = [
            Label("//tools:extract.py"),
            Label("//tools:kb_lib.py"),
            Label("//tools:chunk2kg.py"),
        ],
        main = Label("//tools:extract.py"),
        args = [source, "--check", "--root", ".", "--residency", "$(rootpath %s)" % residency],
        data = _with_gates([chunks, registry, tools, residency]),
        deps = [requirement("rdflib")],  # kb_lib(추출 규약의 단일 정의 위치)가 요구
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

def kb_index(name, srcs, out = "index.md"):
    """단위 지식 head에서 라벨 목록 index.md를 생성한다 (5.6절, 부록 E.2).

    OKF 예약 파일 index.md는 생성물이다 — 손으로 쓰면 본문과 어긋난다.

    Args:
      name: 타깃 이름.
      srcs: 단위 지식 파일 라벨들 (filegroup 가능).
      out: 생성할 파일명 (기본 index.md).
    """
    residency = Label("//defs:kb.bzl")  # labels.py 가 chunk2kg.parse_chunk 를 부른다 — 값 어휘 원본을 액션 입력으로 준다
    native.genrule(
        name = name,
        srcs = srcs + [residency],
        outs = [out],
        cmd = _id_cmd() + _tool("labels") + " --out $@ --residency $(location %s) %s" % (
            residency, " ".join(["$(execpaths %s)" % s for s in srcs])
        ),
        tools = [Label("//tools:labels")],
        toolchains = _id_toolchains(),  # $(KB_ID_BASE) 의 출처 (task 0327 손질 9)
    )

def kb_reference_kg(name, srcs, out = None, ontology = []):
    """단위 지식 본문의 명시적 인용·개념 사용에서 참조 그래프(-kg)를 생성한다 (8.2절). 실행 증거의 `satisfies` 후보도 같은 그래프다.

    본문이 원본이고 이 그래프는 생성물이다 — 목록을 손으로 복제하면 어긋난다.
    인용 대상이 실재하지 않으면 생성이 실패하므로 참조 무결성이 여기서 강제된다.

    Args:
      name: 타깃 이름.
      srcs: 단위 지식 파일 라벨들 (filegroup 가능).
      out: 생성할 TTL 파일명 (기본 <name>.ttl, 접미사 규약상 -kg 권장).
      ontology: 온톨로지 모듈 라벨들. 주면 본문의 `agt:<Term>` 표기 중 온톨로지가 정의한 용어를
        agt:usesConcept 로도 방출한다 (dependency-graph-design §6 복원 경로, 결정 지점 (f)).
    """
    out = out or name + ".ttl"
    # 빈 filegroup(예: 아직 비어 있는 //kb/vv)은 $(execpaths) 에서 분석 에러이므로 단위 지식은 $(SRCS) 로 넘긴다.
    # $(SRCS) 에는 온톨로지 파일도 섞이므로 extract_refs 는 위치 인자 중 .md 만 단위 지식으로 읽는다.
    # 같은 그래프에 실행 증거의 `satisfies` 후보(tools/run_evidence.py, p9-evidence-ledger-with-belief)를 이어 붙인다 — 후보 링크
    # 개체라는 점에서 인용 후보와 같은 자리이고, 소비자(gate_test·metrics·audit·assume_check …)가 이 그래프를 이미 읽는다.
    onto = (" --ontology " + " ".join(["$(execpaths %s)" % o for o in ontology]) + " --") if ontology else ""
    native.genrule(
        name = name,
        srcs = srcs + ontology + [Label("//defs:kb.bzl")],
        outs = [out],
        cmd = (_id_cmd() + _tool("extract_refs") + " --out $@.refs%s $(SRCS) && " % onto +
               _tool("run_evidence") + " --out $@.runs --residency $(location %s) $(SRCS) && " % Label("//defs:kb.bzl") +
               "cat $@.refs $@.runs > $@ && rm -f $@.refs $@.runs"),
        tools = [Label("//tools:extract_refs"), Label("//tools:run_evidence")],
        toolchains = _id_toolchains(),  # $(KB_ID_BASE) 의 출처 (task 0327 손질 9)
    )

def kb_chunk_lint_test(name, chunks = [], ttl = [], waivers = None, **kwargs):
    """단위 지식 토큰 상한(4.1절, 게이트 id `chunk`)·TTL 접미사 규약(0.2절)·.md 단위 지식의 산문 문체(게이트 id `prose`) 린트.

    크기의 단위는 줄이 아니라 토큰이고 상한은 저작 산문 1,092 · `artifact`·`memory` 2,856 이다
    (결정 p1-chunk-unit-is-tokens, 유저 결정 2026-10-01 — 줄 상한 42·200 은 폐지됐다). 계수기는 고정된
    어휘 하나(`o200k_base`)이므로 어휘 파일이 이 테스트의 `data` 이고 경로를 `--vocab` 으로 명시해 넘긴다.

    살아 있는 .md 단위 지식은 첨가와 목록 규칙도 본다 — 게이트 id `addition`·`empty-value`·`list-rules`(STYLEGUIDE §0,
    결정 p4-slot-answers-one-question·p4-three-empty-values, 2026-09-22 승격). 검사 함수는 consistency ⑧·⑨ 와 같다.

    waivers 를 주면(docs/waivers.md, agrtls-practices-review C) 그 게이트 id 들(축 파일)로 면제된 파일의 위반은 세지
    않고 `WAIVED` 줄로만 남긴다. TTL 입력은 산문·첨가·목록 검사 대상이 아니다 — chunk_lint 가 .md 에만 돌린다.
    """
    vocab = Label("@tiktoken_o200k_base//file")  # 크기 판정의 계수기 — 어휘가 없으면 판정을 내릴 수 없다
    args = _flag_args("--chunks", chunks) + _flag_args("--ttl", ttl) + ["--vocab", "$(rootpath %s)" % vocab]
    if waivers:
        args += ["--waivers", "$(rootpath %s)" % waivers]
    py_test(
        name = name,
        srcs = _LINT_SRCS,
        main = Label("//tools:chunk_lint.py"),
        args = args,
        data = _with_gates(chunks + ttl + [vocab] + ([waivers] if waivers else [])),
        deps = [
            requirement("rdflib"),  # kb_lib(접미사 규약의 단일 정의 위치)가 요구
            requirement("tiktoken"),  # 토큰 계수기 (p1-chunk-unit-is-tokens)
        ],
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

def kb_doccheck_test(name, srcs, target_only = [], data = [], empty_dirs = [], waivers = None, gates = None, **kwargs):
    """문서 현행성 게이트 — 죽은 링크·앵커·백틱 경로 + 산문 문체 (tools/doccheck.py, agrtls-practices-review N; STYLEGUIDE §0).

    실재 판정은 runfiles 로 한다 — 문서가 가리키는 파일은 `data` 로 선언돼야 실재한다. 선언되지 않은
    파일을 가리키면 FAIL 이고, 그것이 곧 "문서가 가리키는 것은 하네스에 배선돼 있어야 한다"는 뜻이다.
    glob 은 패키지 경계를 넘지 않으므로 다른 패키지의 문서는 그 패키지의 filegroup 으로 넘긴다.

    Args:
      name: 테스트 이름.
      srcs: 검사할 문서 라벨들 (안에서 나가는 링크·경로를 본다). 비어 있으면 SKIP(비영 종료).
      target_only: 링크 대상으로만 쓰는 문서 라벨들 — srcs 에도 있으면 검사하지 않는다 (유저 문서
        docs/agent-knowledge-system-notes.md). 빈 filegroup 은 줄 수 없다 ($(rootpaths) 가 비면 분석 에러).
      data: 문서가 가리키는 파일들의 라벨 (filegroup 가능, 비어 있어도 된다) — 실재의 근거.
      empty_dirs: 파일이 없어 runfiles 에 나타나지 않는 디렉토리(빈 패키지 — kb/vv, space 처럼 자리만 있는 것).
        문서가 그 디렉토리를 가리키는 것은 옳으므로 여기서 실재를 선언한다.
      waivers: docs/waivers.md 라벨. 주면 게이트 id `prose`(축 파일)로 면제된 문서의 산문 위반(경어·감탄)은 세지 않는다.
      gates: 게이트 등록부의 원본 라벨 (//defs:kb.bzl). 주면 `docs/tools.md` 게이트 총람이 `GATES` 리터럴의
        투영인지 본다 — 표의 `id` 열에 등록부 밖의 id 가 있으면 FAIL 이고, 총람에 없는 등록 id 는 보고다
        (3단계에서 표 자체를 생성 뷰로 바꾼다).
      **kwargs: py_test 로 전달.
    """
    args = ["$(rootpaths %s)" % s for s in srcs]
    for t in target_only:
        args += ["--target-only", "$(rootpaths %s)" % t]
    for d in empty_dirs:
        args += ["--empty-dir", d]
    if waivers:
        args += ["--waivers", "$(rootpath %s)" % waivers]
    if gates:
        args += ["--gates", "$(rootpath %s)" % gates]
    py_test(
        name = name,
        srcs = _DOCCHECK_SRCS,
        main = Label("//tools:doccheck.py"),
        args = args,
        data = _with_gates(srcs + target_only + data + ([waivers] if waivers else [])),
        deps = [requirement("rdflib")],  # kb_lib(종료 코드 규약의 단일 정의 위치)가 요구
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

def kb_gendoc_test(name, docs, data = [], empty_dirs = [], **kwargs):
    """생성 문서 게이트 — 에이전트가 만드는 마크다운의 규약 G1~G18 (tools/gendoc.py, 유저 지시 2026-09-21).

    `kb_doccheck_test` 와 달리 검사 대상이 **생성물**이다. 생성 뷰 타깃을 그대로 `docs` 에 주면
    테스트가 그것을 빌드해 runfiles 에 놓고, 같은 runfiles 로 링크 대상의 실재를 판정한다 —
    생성물이 가리키는 파일도 `data` 에 선언돼야 실재한다.

    Args:
      name: 테스트 이름.
      docs: 검사할 생성 문서 타깃들 (genrule·rule 의 출력, 또는 생성 트리 파일의 filegroup).
      data: 생성물이 가리키는 파일들의 라벨 — 실재의 근거.
      empty_dirs: 파일이 없어 runfiles 에 나타나지 않지만 실재하는 디렉토리(빈 패키지).
      **kwargs: py_test 로 전달.
    """
    args = ["$(rootpaths %s)" % d for d in docs]
    for d in empty_dirs:
        args += ["--empty-dir", d]
    py_test(
        name = name,
        srcs = _GENDOC_SRCS,
        main = Label("//tools:gendoc.py"),
        args = args,
        data = _with_gates(docs + data),
        deps = [requirement("rdflib")],  # kb_lib(규약의 단일 정의 위치)가 요구
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

def kb_runner_env_test(name, probe = "chunk_lint", **kwargs):
    """실행기 환경 격리 게이트 — 테스트 케이스의 명령이 실행기의 파이썬·runfiles 문맥을 물려받지 않는지 판정한다
    (tools/vv_run_env_test.py, 결정 p8-verifier-env-isolation, 주석 runner-env-leaks-into-case).

    다른 게이트와 달리 검사 대상이 **도구 자신의 동작**이다. 실행기 전체는 테스트 케이스가 `bazel test` 를 부르므로
    테스트 타깃이 될 수 없지만(중첩 실행), `clean_env()` 와 `run_command()` 는 bazel 을 부르지 않는다.
    대상을 격리의 동작으로 좁히면 중첩 없이 `bazel test //...` 안에 든다.

    자극은 실제 하위 프로세스다 — `probe` 검증기의 소스를 data 로 놓아 runfiles 에서 `python3 tools/<probe>.py`
    로 부른다. 그 형태가 테스트 케이스가 쓰는 형태와 같아야 격리가 테스트 케이스에 대해 판정된다.

    Args:
      name: 테스트 이름.
      probe: 하위 프로세스로 띄울 읽기 전용 검증기 이름 (vv_run.READ_ONLY_VERIFIERS 안).
      **kwargs: py_test 로 전달.
    """
    py_test(
        name = name,
        srcs = _RUNNER_ENV_SRCS,
        main = Label("//tools:vv_run_env_test.py"),
        args = ["--probe", probe],
        data = _with_gates([Label("//tools:%s.py" % probe)]),
        # 호스트 환경(HOME 등)을 물려받지 않는다. 테스트 케이스의 `python3 ` 명령은 vv_run 이 자기 `sys.executable`(밀폐 툴체인)과
        # 자기 pip 폐포의 `PYTHONPATH` 로 바꿔 돌리므로(vv_run.verifier_env, 2026-10-01) 호스트 사용자 site-packages 가
        # 필요 없다. 서드파티 의존은 아래 deps 가 그 폐포에 올린다. 격리가 깨지면 `import kb_lib` 에서 죽는다
        deps = [
            requirement("rdflib"),  # kb_lib(종료 코드 규약의 단일 정의 위치)가 요구
            requirement("pyyaml"),  # vv_run 이 테스트 케이스 본문의 `yaml` 펜스를 읽는다 — import 에 필요하다
        ],
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

def kb_channel_lint_test(name, harness, waivers, decisions, ontology, graphs, send_check = None, **kwargs):
    """하네스 채널 규약 게이트 — 메시지·질문지의 어휘·단일 작성자·필수 절·짝 없는 완료·경어·식별자 옆 한글 이름 (tools/channel_lint.py, 게이트 id `channel`).

    프로토콜 원본은 harness/README.md 다. 면제는 코드가 아니라 `waivers`(docs/waivers.md)의 선언으로 한다 —
    게이트 id `channel`, 축 파일. 종료 코드는 1 판정 · 2 설정 · 3 미실행이다. 하네스 패키지가 py_test 를 직접 쓰던
    자리를 대신한다 (STYLEGUIDE §6, pe-knowledge-files-are-gate-inputs; 유저 결정 Q5-a). 이름 원천 셋은 식별자 옆
    한글 이름 검사의 입력이다 (유저 답 Q103 3번).

    메시지·질문지는 bazel 입력이 아니다(유저 답 Q-0061 Q152-a). 메시지는 git 밖 런타임 파일이고 mark.sh 가 빌드 도중에도
    archive/ 로 옮기므로, 분석 단계에 잡은 목록을 실행 단계에 읽으면 "No such file" 로 깨진다. 그래서 `harness` 파일 하나만
    입력으로 주고, 도구가 그 runfiles 심볼릭 링크의 실경로를 따라 소스 트리의 하네스 루트에 닿아 디렉토리를 실행 시점에 읽는다
    (kb_gate_input_test 와 같은 해법). 입력 해시로는 메시지의 변화를 알 수 없으므로 캐시하지 않는다(`external`).

    Args:
      name: 테스트 이름.
      harness: 하네스 루트에 있는 git 추적 파일의 라벨 (harness/README.md) — 그 실경로의 부모가 하네스 루트다.
      waivers: docs/waivers.md 라벨.
      decisions: 결정 기록을 담은 라벨 — `kb/dev/decision/<slug>/conclusion.md` 만 읽는다 (slug 의 한글 이름).
      ontology: 온톨로지 모듈 라벨 (`agt:` 의 한글 이름).
      graphs: 개체 그래프 라벨 목록 (`id:` 의 한글 이름).
      send_check: 발신 전 검사 바이너리의 이름 — 주면 같은 이름 원천으로 `channel_lint.py --message` 를 돌리는 py_binary 와
        그 인수 파일(`<send_check>.args`, 줄마다 인수 하나, 경로는 runfiles 의 `_main` 기준)을 만든다. send.sh 가 보내기 전에
        메시지 하나를 이것으로 검사한다. `args` 속성은 `bazel run`·`bazel test` 만 쓰므로 인수 파일로 싣는다 — 시험의
        runfiles 안에서도, bazel-bin 의 실행 파일로도 같은 인수가 따라간다.
      **kwargs: py_test 로 전달.
    """
    if send_check:
        native.genrule(
            name = send_check + "_args",
            srcs = [decisions, ontology] + graphs,
            outs = [send_check + ".args"],
            cmd = "{ echo --decisions; printf '%s\\n' $(rootpaths " + decisions + "); echo --ontology; printf '%s\\n' $(rootpaths " +
                  ontology + "); echo --graphs; " + " ".join(["printf '%s\\n' $(rootpaths " + g + ");" for g in graphs]) + " } > $@",
        )
        py_binary(
            name = send_check,
            srcs = [Label("//tools:channel_lint.py")],
            main = Label("//tools:channel_lint.py"),
            data = [":" + send_check + "_args", decisions, ontology] + graphs,
            deps = [Label("//tools:kb_lib")],
            **_with_id({})
        )
    py_test(
        name = name,
        srcs = [Label("//tools:channel_lint.py")],
        main = Label("//tools:channel_lint.py"),
        args = ["--waivers", "$(rootpath %s)" % waivers, "--harness", "$(rootpath %s)" % harness,
                "--decisions", "$(rootpaths %s)" % decisions, "--ontology", "$(rootpaths %s)" % ontology, "--graphs"] +
               ["$(rootpaths %s)" % g for g in graphs],
        data = [harness, waivers, decisions, ontology] + graphs,
        deps = [Label("//tools:kb_lib")],  # 게이트 등록부 리터럴은 kb_lib 타깃이 runfiles 에 싣는다
        size = kwargs.pop("size", "small"),
        tags = kwargs.pop("tags", []) + ["external"],
        **_with_id(kwargs)
    )

def kb_endorse_test(name, src, **kwargs):
    """인수 도구의 동작 게이트 — 임시 작업공간에서 `verified` 누적의 세 경우와 `by` 정확 비교를 본다 (유저 답 Q206-a).

    `kb_runner_env_test` 처럼 검사 대상이 도구 자신의 동작이다. 도구를 하위 프로세스로 부르므로 도구와 `kb_lib`·`chunk2kg` 가 data 다.

    Args:
      name: 테스트 이름.
      src: 시험 소스 (호출 패키지의 `endorse_test.py`).
      **kwargs: py_test 로 전달.
    """
    py_test(
        name = name,
        srcs = [src],
        main = src,
        data = _with_gates([Label("//tools:endorse.py"), Label("//tools:kb_lib.py"), Label("//tools:chunk2kg.py")]),
        deps = [requirement("rdflib")],  # kb_lib 이 요구
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

def kb_harness_scripts_test(name, src, scripts, **kwargs):
    """하네스 채널 스크립트의 동작 게이트 — 임시 채널(TEST_TMPDIR)에서 send → inbox → read-msg → mark 흐름과 거부 규칙을 본다.

    `kb_runner_env_test` 처럼 검사 대상이 도구 자신의 동작이다. 스크립트는 호스트 bash 로 돈다. 하네스 패키지가
    py_test 를 직접 쓰던 자리를 대신한다 (STYLEGUIDE §6, pe-knowledge-files-are-gate-inputs; 유저 결정 Q5-a).

    Args:
      name: 테스트 이름.
      src: 테스트 소스 (호출 패키지의 `scripts_test.py`).
      scripts: 판정 대상 스크립트 라벨들.
      **kwargs: py_test 로 전달.
    """
    py_test(
        name = name,
        srcs = [src],
        main = src,
        data = scripts,
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )

def kb_frozen_docs_test(name, docs, **kwargs):
    """동결 문서 게이트 — 문서의 sha256 이 `kb_lib.FROZEN_DOCS` 의 고정값과 같은지 본다 (tools/doccheck.py --frozen, 게이트 id `frozen`).

    노트는 기획 원본으로 동결한다(결정 p0-service-is-a-three-layer-wiki, 유저 답 Q15-c). 해시가 상수에 있으므로 고치려면
    상수를 같은 커밋에서 바꿔야 하고, 의도하지 않은 변경은 남지 않는다.

    Args:
      name: 테스트 이름.
      docs: 동결 문서 라벨들 (`FROZEN_DOCS` 의 키 전부가 여기 있어야 한다).
      **kwargs: py_test 로 전달.
    """
    py_test(
        name = name,
        srcs = _DOCCHECK_SRCS,
        main = Label("//tools:doccheck.py"),
        args = ["--frozen"] + ["$(rootpaths %s)" % d for d in docs],
        data = _with_gates(docs),
        deps = [requirement("rdflib")],  # kb_lib(동결 해시의 단일 정의 위치)가 요구
        size = kwargs.pop("size", "small"),
        **_with_id(kwargs)
    )
