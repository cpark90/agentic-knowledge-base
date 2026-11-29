"""공용 그래프 적재·어휘 헬퍼.

접미사 규약(노트 0.2절)과 네임스페이스(0.3절, 0.7절)의 단일 정의 위치.
"""

from __future__ import annotations

import hashlib
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from rdflib import Graph, Namespace, RDF, RDFS, OWL, URIRef
from rdflib.namespace import SKOS

# 본문을 떼는 규칙과 토큰 계수기의 단일 정의 위치는 `chunk2kg` 다 — head 액션은 타깃마다 돌고 rdflib 를 싣지 않으므로
# (`py_binary //tools:chunk2kg` 의 deps 가 비어 있다) 계수기가 이 모듈에 있으면 액션마다 rdflib 적재를 문다.
# 여기서는 이름만 다시 내보낸다: 쓰는 자리는 `kb_lib.body_text`·`kb_lib.token_count` 하나다 (STYLEGUIDE §7 단일 정의 위치).
try:  # PLANES·LEVELS·STATES 리터럴 읽기 함수의 단일 정의 위치도 chunk2kg 하나다(오케스트레이터 판정, 2026-09-27) —
    from tools.chunk2kg import load_plane_level_state  # bazel runfiles: 워크스페이스 루트가 sys.path 에 있다
    from tools.chunk2kg import BODY_SLOT_MARKERS  # 본문 슬롯 표지 낱말의 단일 정의 위치 — 겹침 검사(아래)의 입력
    from tools.chunk2kg import BODY_SLOT_SPAN, body_slot_mark  # 표지 판정의 단일 정의 위치 — 방출·decision-role·consistency 가 쓴다
    from tools.chunk2kg import NORM_HEAD_KEYS, NORM_SECTION_KEYS, plane_of_class
    from tools.chunk2kg import ID_BASE, ID_BASE_DEFAULT, ID_BASE_ENV, runfiles_repo_dirs  # noqa: F401 — `id:` 이름공간의 단일 정의 위치 (task 0327 손질 9)
    from tools.chunk2kg import (TOKENIZER_NAME, TOKENIZER_PACKAGE, TOKENIZER_PACKAGE_VERSION,  # noqa: F401
                                TOKENIZER_VOCAB_ENV, TOKENIZER_VOCAB_FILE, TOKENIZER_VOCAB_REPO,
                                TOKENIZER_VOCAB_SHA256, body_text, load_tokenizer, token_count,
                                tokenizer_vocab_fingerprint, tokenizer_vocab_path)
except ImportError:
    from chunk2kg import load_plane_level_state  # 직접 실행: 스크립트 디렉토리 기준 (chunk2kg.py 가 같은 srcs 에 있어야 한다)
    from chunk2kg import BODY_SLOT_MARKERS
    from chunk2kg import BODY_SLOT_SPAN, body_slot_mark
    from chunk2kg import NORM_HEAD_KEYS, NORM_SECTION_KEYS, plane_of_class
    from chunk2kg import ID_BASE, ID_BASE_DEFAULT, ID_BASE_ENV, runfiles_repo_dirs  # noqa: F401 — `id:` 이름공간의 단일 정의 위치 (task 0327 손질 9)
    from chunk2kg import (TOKENIZER_NAME, TOKENIZER_PACKAGE, TOKENIZER_PACKAGE_VERSION,  # noqa: F401
                          TOKENIZER_VOCAB_ENV, TOKENIZER_VOCAB_FILE, TOKENIZER_VOCAB_REPO,
                          TOKENIZER_VOCAB_SHA256, body_text, load_tokenizer, token_count,
                          tokenizer_vocab_fingerprint, tokenizer_vocab_path)

# 이 체계 고유 어휘 (노트 0.3절, 0.7절)
AGT = Namespace("https://agentic-knowledge-base.dev/agt/")
ID = Namespace(ID_BASE)  # 단위 지식 IRI 이름공간 — 리터럴은 chunk2kg.ID_BASE_DEFAULT 하나이고 KB_ID_BASE 가 바꾼다 (task 0327 손질 9)
PROV = Namespace("http://www.w3.org/ns/prov#")  # 출처·귀속·특수화는 PROV-O 만 쓴다 (STYLEGUIDE §5)

# 외부 표준 어휘 — 정의를 변경하지 않고 그대로 쓴다 (0.3절)
WELL_KNOWN_PREFIXES = (
    "http://www.w3.org/1999/02/22-rdf-syntax-ns#",   # rdf
    "http://www.w3.org/2000/01/rdf-schema#",          # rdfs
    "http://www.w3.org/2002/07/owl#",                 # owl
    "http://www.w3.org/2001/XMLSchema#",              # xsd
    "http://www.w3.org/2004/02/skos/core#",           # skos
    "http://www.w3.org/ns/shacl#",                    # sh
    "http://www.w3.org/ns/prov#",                     # prov
    "http://purl.org/dc/terms/",                      # dcterms
    "http://purl.org/co/",                            # co (Collections Ontology)
    "http://purl.obolibrary.org/obo/",                # bfo / iao / ro
)

# 산출물 접미사 (0.2절 + SHACL shape 파일용 -shapes 확장)
ALLOWED_TTL_SUFFIXES = (
    "-ontology",
    "-rules",
    "-shapes",
    "-space",
    "-kg",
    "-odd",
)

# 개체 IRI 접두사 (docs/rules.md §개체 IRI 접두사) — 카탈로그 정합성 검사(validate `catalog`)가 역할 ↔ 적용 범위 대응을
# id:role-<slug> ↔ id:scope-<slug> 로 푼다. 카탈로그에 역할→적용 범위 술어는 없고 슬러그가 대응의 원본이다 (STYLEGUIDE §5)
ROLE_ID_PREFIX = "role-"
SCOPE_ID_PREFIX = "scope-"
# ODD 동적 요소 — 역할별 agt:maxConcurrent 합의 상한 (AGENTS.md 역할 절, kb/odd/project-odd.yml concurrent_agents)
CONCURRENT_AGENTS_CONDITION = ID["cond-concurrent-agents"]
# ══ 게이트 등록부와 저장소 경계 ════════════════════
# 단일 정의 위치가 `defs/kb.bzl` 의 리터럴이고 파이썬이 그것을 읽어 파생하는 것 둘 — 게이트 id 와 수준 허용표다.
# 둘 다 분석 시점 판정에 쓰이므로 표가 Starlark 쪽에 살고, 읽기 함수와 파생이 이 장에 있다 (M1 단일 정의 위치).

# ── 게이트 등록부의 파생 (`GATES` → 모듈 속성 `<이름>_GATE`) — 상수를 손으로 두지 않는다 (M1, 2026-10-02) ───────
# 단일 정의 위치는 `defs/kb.bzl` 의 `GATES`·`TOOL_TAGS` 리터럴이다(`RESIDENCY`·`EXTRACTED_SOURCES` 와 같은 해법).
# Starlark 는 파일을 읽지 못하므로 분석 시점에 쓰이는 표가 그쪽에 살고 파이썬은 리터럴을 읽어 파생한다.
# 파생은 **적재 시점**이고 이름은 id 를 대문자 밑줄로 옮긴 것이다 — `chunk` → `CHUNK_GATE` · `judge-log` →
# `JUDGE_LOG_GATE`. 리터럴에서 id 를 지우면 그 이름을 쓰는 도구가 적재 시점에 `AttributeError` 로 죽는다
# (음성 시험 ②, 유저 지시 2026-10-01) — 조용히 빈 태그로 돌지 않는다. 리터럴을 못 읽으면 ValueError 다.
GATES_NAME = "GATES"            # 게이트 등록부 리터럴의 이름
GATES_TAIL_NAME = "GATES_TAIL"  # 그 이어짐 리터럴의 이름 — 리터럴 하나가 추출 단위 지식 하나라 인용 상한을 넘지 않게 id 순서로 잇는다
TOOL_TAGS_NAME = "TOOL_TAGS"    # 게이트가 아닌 도구 태그 목록 리터럴의 이름
GATE_LAYER_NAME = "GATE_LAYER"  # 게이트가 속한 서비스 층(전부 하나) 리터럴의 이름
GATE_ID_PREFIX = "gate-"        # 개체 IRI 접두사 (docs/rules.md §개체 IRI 접두사) — id:gate-<게이트 id>
VIEWS_NAME = "VIEWS"            # 생성 뷰 표(뷰 타깃 → 생성 도구) 리터럴의 이름 — 투영 그래프의 원본
VIEW_ID_PREFIX = "view-"        # 투영 개체 IRI 접두사 — id:view-<패키지·이름의 `/`·`:` 를 `-` 로> (agt:View)
SKILL_ID_PREFIX = "skill-"      # 투영 개체 IRI 접두사 — id:skill-<skill 이름> (agt:Skill, 원본 표는 SKILLS)
# ── 동결 문서 — 고치지 않는 원본 문서와 그 sha256 (유저 답 Q15-c, 결정 p0-service-is-a-three-layer-wiki "노트는 동결한다") ──
# 게이트 `frozen`(doccheck --frozen)이 파일의 sha256 을 이 값과 대조한다. 고치려면 이 상수도 같은 커밋에서 바꿔야 하므로
# 의도하지 않은 변경은 남지 않고 의도한 변경은 이 줄의 diff 로 드러난다. 정정은 유저 의도 대 노트의 어긋남이 확인된 자리에만 한다.
FROZEN_DOCS = {
    "docs/agent-knowledge-system-notes.md": "3e948a2cd19d49a2c4ebd70aa26ca8d12855c603e016aa5317bfc4cbf561f9c7",
}
GATES_BZL_ENV = "KB_GATES_BZL"  # 리터럴 파일의 경로를 하네스가 직접 주는 자리 (runfiles 밖 실행)
# 게이트 태그의 표기 — 도구가 찍는 `FAIL [<id>]` 꼴과 메시지 머리의 `[<id>]` 꼴 둘이다. 게이트 `gate-registry`
# 가 이 두 정규식으로 코드 전수를 훑어 리터럴 밖의 태그를 잡는다.
GATE_TAG_KINDS = ("FAIL", "WARN", "CONFIG", "SKIP", "WAIVED", "PASS")
GATE_TAG_RE = re.compile(r"\b(?:%s)\s+\[([a-z][a-z0-9-]{1,30})\]" % "|".join(GATE_TAG_KINDS))
GATE_TAG_HEAD_RE = re.compile(r"^\[([a-z][a-z0-9-]{1,30})\]\s")  # 뒤에 공백 — 정규식의 문자 클래스(`[a-z]…`)와 가른다


def gates_bzl_path() -> Path:
    """`GATES` 리터럴이 사는 `defs/kb.bzl` 의 경로 — 환경 변수 · runfiles · 소스 트리 순으로 찾는다.

    runfiles 에서는 `//defs:kb.bzl` 이 `py_library //tools:kb_lib` 의 `data` 로 따라오므로 이 모듈의 위치에서
    워크스페이스 루트를 거슬러 찾는다. 못 찾으면 FileNotFoundError 다 — 판정 불가지 통과가 아니다.
    """
    env = os.environ.get(GATES_BZL_ENV)
    if env:
        return Path(env)
    here = Path(__file__)
    for base in (here.parent, here.resolve().parent):
        for up in range(1, 5):
            cand = base.parents[up - 1] / "defs" / "kb.bzl"
            if cand.is_file():
                return cand
    raise FileNotFoundError(
        "defs/kb.bzl 을 찾을 수 없다 — 게이트 등록부 GATES 의 단일 정의 위치다. "
        "py_test·py_binary 의 data 에 //defs:kb.bzl 을 더하거나 %s 로 경로를 준다" % GATES_BZL_ENV)


def load_gates(path: str | Path | None = None) -> dict[str, dict[str, str]]:
    """`defs/kb.bzl` 의 `GATES` 리터럴을 읽는다 — id → {tier, tool, ko, desc, decision} (load_residency 와 같은 해법).

    `path` 가 없으면 `gates_bzl_path()` 가 찾는다. 리터럴을 못 읽으면 ValueError 다 — 등록부가 조용히 비면
    태그 집합 대조가 무력해지므로 통과시키지 않는다.
    """
    import ast

    p = Path(path) if path else gates_bzl_path()
    text = p.read_text(encoding="utf-8")
    parts = []
    for name in (GATES_NAME, GATES_TAIL_NAME):  # 앞 리터럴과 그 이어짐 — 합친 것이 등록부다
        m = re.search(rf"^\s*{re.escape(name)}\s*=\s*\{{(.*?)^\}}", text, re.M | re.S)
        if not m:
            raise ValueError(f"{p}: {name} 리터럴을 찾을 수 없다")
        body = re.sub(r"#[^\n]*", "", m.group(1))  # Starlark 주석 제거 — 값 안에 # 을 쓰지 않는다
        parts.append(ast.literal_eval("{" + body + "}"))
    head, tail = parts
    if not head:
        raise ValueError(f"{p}: {GATES_NAME} 가 비어 있다 — 게이트 없는 하네스는 하네스가 아니다")
    if tail and max(head) >= min(tail):
        raise ValueError(f"{p}: {GATES_TAIL_NAME} 의 첫 id {min(tail)!r} 가 {GATES_NAME} 의 마지막 id {max(head)!r} 뒤가 아니다 — "
                         f"두 리터럴은 id 순서로 잇고 서로소다")
    return {**head, **tail}


def load_bzl_list(path: str | Path, name: str) -> tuple[str, ...]:
    """`defs/kb.bzl` 의 이름 목록 리터럴을 읽는다 — 리터럴 읽기의 단일 정의 위치(`load_extracted_sources` 가 이것을 쓴다).

    값은 문자열 목록이고 Starlark 주석은 지운 뒤 `ast.literal_eval` 로 읽는다. 못 읽으면 ValueError 다 —
    판정 불가지 통과는 조용히 비는 것과 같다.
    """
    import ast

    text = Path(path).read_text(encoding="utf-8")
    m = (re.search(rf"^\s*{re.escape(name)}\s*=\s*\[([^\[\]\n]*)\]\s*$", text, re.M)  # 한 줄 꼴을 먼저 본다
         or re.search(rf"^\s*{re.escape(name)}\s*=\s*\[(.*?)^\]", text, re.M | re.S))  # 여러 줄 꼴
    if not m:
        raise ValueError(f"{path}: {name} 목록을 찾을 수 없다")
    body = re.sub(r"#[^\n]*", "", m.group(1))  # Starlark 주석 제거 — 값 안에 # 을 쓰지 않는다
    return tuple(ast.literal_eval("[" + body + "]"))


def load_bzl_dict(path: str | Path, name: str, allow_empty: bool = False) -> dict[str, str]:
    """`defs/kb.bzl` 의 문자열 → 문자열 사전 리터럴을 읽는다 — `VIEWS` 처럼 키마다 값 하나인 자리.

    `load_gates` 와 같은 해법이다(Starlark 주석을 지운 뒤 `ast.literal_eval`). 못 읽으면 ValueError 다. 비어도
    ValueError 다 — 표가 조용히 비면 그 표의 투영도 조용히 빈다. `allow_empty` 는 비어 있는 것이 선언된 상태인
    표(`NORM_DOCS` — 문서를 옮기기 전)만 준다. 한 줄 꼴(`NAME = {}`)과 여러 줄 꼴을 둘 다 읽는다.
    """
    import ast

    text = Path(path).read_text(encoding="utf-8")
    m = (re.search(rf"^\s*{re.escape(name)}\s*=\s*\{{([^{{}}\n]*)\}}\s*$", text, re.M)  # 한 줄 꼴을 먼저 본다
         or re.search(rf"^\s*{re.escape(name)}\s*=\s*\{{(.*?)^\}}", text, re.M | re.S))
    if not m:
        raise ValueError(f"{path}: {name} 사전을 찾을 수 없다")
    table = ast.literal_eval("{" + re.sub(r"#[^\n]*", "", m.group(1)) + "}")
    if not table and not allow_empty:
        raise ValueError(f"{path}: {name} 가 비어 있다")
    return table


def load_bzl_scalar(path: str | Path, name: str) -> str:
    """`defs/kb.bzl` 의 문자열 스칼라 리터럴을 읽는다 — `GATE_LAYER` 처럼 값이 하나인 자리."""
    text = Path(path).read_text(encoding="utf-8")
    m = re.search(rf"^\s*{re.escape(name)}\s*=\s*[\"']([^\"'\n]*)[\"']", text, re.M)
    if not m:
        raise ValueError(f"{path}: {name} 값을 찾을 수 없다")
    return m.group(1)


def load_tool_tags(path: str | Path | None = None) -> tuple[str, ...]:
    """`defs/kb.bzl` 의 `TOOL_TAGS` 리터럴 — 게이트가 아닌 도구 태그(입력 문제·보고)의 둘째 경계다."""
    return load_bzl_list(Path(path) if path else gates_bzl_path(), TOOL_TAGS_NAME)


def gate_constant_name(gate_id: str) -> str:
    """게이트 id → 파생 상수 이름 — `chunk` → `CHUNK_GATE` · `judge-log` → `JUDGE_LOG_GATE`."""
    return gate_id.replace("-", "_").upper() + "_GATE"


def scan_gate_tags(paths) -> dict[str, list[str]]:
    """소스 파일에서 게이트 태그를 전수로 뽑는다 — 태그 id → 나온 자리들 (게이트 `gate-registry` 의 입력).

    `FAIL [<id>]` 꼴과 메시지 머리의 `[<id>]` 꼴 둘을 본다. 주석과 docstring 은 세지 않는다 — 설명문의
    예시가 태그로 세어지면 등록부 대조가 설명문을 따라가게 된다. 파이썬은 `ast` 로 문자열 노드만 보고
    Starlark(`.bzl`)는 파서가 없어 본문 전수를 본다.
    """
    import ast

    hits: dict[str, list[str]] = {}
    for path in paths:
        p = Path(path)
        text = p.read_text(encoding="utf-8")
        if p.suffix == ".py":
            tree = ast.parse(text)
            skip = set()
            for node in ast.walk(tree):
                if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    if ast.get_docstring(node, clean=False) is not None and isinstance(node.body[0], ast.Expr):
                        skip.add(id(node.body[0].value))
            for node in ast.walk(tree):
                if id(node) in skip:
                    continue
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    chunk = node.value
                elif isinstance(node, ast.JoinedStr):
                    chunk = "".join(v.value if isinstance(v, ast.Constant) else "\x00" for v in node.values)
                else:
                    continue
                found = [m.group(1) for m in GATE_TAG_RE.finditer(chunk)]
                head = GATE_TAG_HEAD_RE.match(chunk)
                if head:
                    found.append(head.group(1))
                for gid in found:
                    hits.setdefault(gid, []).append(f"{p.as_posix()}:{node.lineno}")
        else:
            for m in GATE_TAG_RE.finditer(text):
                hits.setdefault(m.group(1), []).append(f"{p.as_posix()}:{text[:m.start()].count(chr(10)) + 1}")
    return hits


GATES = load_gates()
TOOL_TAGS = load_tool_tags()
for _gate_id in GATES:  # 파생 — 상수를 손으로 두지 않는다. 리터럴에 없는 이름은 적재 시점에 없다
    globals()[gate_constant_name(_gate_id)] = _gate_id
for _tool_tag in TOOL_TAGS:  # 도구 태그는 `<이름>_TAG` 로 갈린다 — 게이트가 아니라는 사실이 이름에 있다
    globals()[_tool_tag.replace("-", "_").upper() + "_TAG"] = _tool_tag
# ── 게이트 총람 표 — 손 문서(`docs/tools.md`) 안의 생성 구간 (유저 답 Q150-a) ────────────────────────────
# 총람 표는 등록부 `GATES` 의 투영이고 손으로 쓴 셀이 없다. 표 앞뒤의 산문은 손 문서로 남고 두 표지 사이의 구간만
# 생성한다. 생성기는 `gates2kg --catalogue <문서>` 이고 검사는 `doccheck --gates`(`//:doccheck_test`)가 같은 함수로
# 다시 그려 바이트로 비교한다 — 생성기와 게이트가 한 렌더러를 공유한다(`check_gendoc` 과 같은 자리).
# 게이트의 배경·해소·측정은 등록부가 아니라 `decision` 키가 가리키는 결정에 있고 표는 그 결정에 링크한다.
GATE_CATALOGUE_OPEN = ("<!-- 생성 시작: 게이트 등록부 defs/kb.bzl 의 GATES 투영 — 손으로 고치지 않는다. "
                       "재생성 python3 tools/gates2kg.py --catalogue docs/tools.md, 검사 //:doccheck_test -->")
GATE_CATALOGUE_CLOSE = "<!-- 생성 끝 -->"
GATE_CATALOGUE_HEADER = ("id", "게이트", "무엇을 거부하는가", "실행 계층", "판정 도구", "결정")
DECISION_DIR = "kb/dev/decision"


def gate_catalogue_table(gates: dict[str, dict[str, str]], tiers: tuple[str, ...] | list[str], doc: str) -> list[str]:
    """등록부 → 총람 표의 줄들. 행 순서는 실행 계층(`GATE_TIERS` 선언 순)과 id 다.

    `doc` 은 표가 들어갈 문서의 저장소 상대 경로이고 결정 링크의 상대 경로를 정한다. 셀은 등록부의 값을 그대로
    옮긴다 — `|` 는 셀 구분자라 이스케이프한다.
    """
    order = {t: i for i, t in enumerate(tiers)}
    base = os.path.dirname(doc) or "."

    def cell(s: str) -> str:
        return s.replace("|", "\\|")

    lines = ["| " + " | ".join(GATE_CATALOGUE_HEADER) + " |", "|" + "---|" * len(GATE_CATALOGUE_HEADER)]
    for gid in sorted(gates, key=lambda g: (order.get(gates[g]["tier"], len(order)), g)):
        s = gates[gid]
        link = os.path.relpath(f"{DECISION_DIR}/{s['decision']}/conclusion.md", base).replace(os.sep, "/")
        lines.append(f"| `{gid}` | {cell(s['ko'])} | {cell(s['desc'])} | {s['tier']} | `{s['tool']}` | "
                     f"[`{s['decision']}`]({link}) |")
    return lines


def gate_catalogue_block(text: str) -> tuple[int, int] | None:
    """문서 줄들에서 생성 구간의 (여는 표지 줄 색인, 닫는 표지 줄 색인) — 표지가 하나씩 정확히 없으면 None 이다."""
    lines = text.split("\n")
    opens = [i for i, l in enumerate(lines) if l == GATE_CATALOGUE_OPEN]
    closes = [i for i, l in enumerate(lines) if l == GATE_CATALOGUE_CLOSE]
    if len(opens) != 1 or len(closes) != 1 or closes[0] < opens[0]:
        return None
    return opens[0], closes[0]


def splice_gate_catalogue(text: str, table: list[str]) -> str | None:
    """문서의 생성 구간을 표로 바꾼 전문 — 표지가 없거나 겹치면 None 이다(손 산문을 덮어쓰지 않는다)."""
    span = gate_catalogue_block(text)
    if span is None:
        return None
    lines = text.split("\n")
    return "\n".join(lines[: span[0] + 1] + [""] + table + [""] + lines[span[1]:])


# ── 두 KB 의 경계와 수준 허용표와 그래프 적재 (pe-storage-layout · M1 단일 정의 위치 · 2.3절 정의 경계) ──────────
# 두 KB 의 경로 접두 (pe-storage-layout) — 역할의 agt:writesIn 값이자 단위 지식 assertionLocation 의 KB 판정 기준 (p8-vv-roles, 2026-09-19).
# gen_build 는 rdflib 없이 돌므로 같은 접두를 자체 상수(VV_ROOT)로 갖는다 — chunk2kg 의 PLANE 상수와 같은 사유
KB_DEV = "kb/dev"
KB_VV = "kb/vv"
KB_ROOTS = (KB_DEV, KB_VV)
# 테스트 케이스의 generated.by — 역할이 아니라 프로세스다(writer 검사 밖). 단일 정의 위치는 여기이고 소비자는 `tools/case_gen.py`(테스트 케이스를 쓴다)와
# `tools/link.py`(테스트 케이스의 derivesFrom 은 생성기가 자기 시나리오로 쓰므로 후보로 내지 않는다)다
CASE_GEN_ACTOR = "process:case_gen"


def kb_of(location: str) -> str:
    """단위 지식 위치(assertionLocation)가 속한 KB — kb/vv/ 아래면 V&V KB, 그 밖(kb/dev·chunks/…)은 개발 KB."""
    return KB_VV if location.startswith(KB_VV + "/") else KB_DEV


def cross_kb_link(kind: str, src: tuple, dst: tuple) -> bool:
    """링크가 KB 를 가로지르는 금지 링크인가 — 끝점은 `(KB, plane, 수준)` 이다(KB 는 `kb_of` 의 값).

    KB 사이 링크는 `verifies` 하나다 (p6-executable-splits-by-kb, docs/rules.md §8). 예외는 정제 계층의 functional 행
    하나다 — V&V 검증 목표(kb/vv requirement, functional) → 개발 요구 `derivesFrom` (p8-scenario-ladder-rungs 결론
    "functional 검증 목표 ↔ 요구 — derives-from 필수", TIM 칸 `("derivesFrom", "requirement", "requirement")`).
    판정의 단일 정의 위치다 — 소비자는 복원 후보 생성기 `tools/link.py` 의 `violation`(후보 탈락)과 게이트
    `cross-kb-link`(`tools/validate.py` 의 `check_cross_kb_link`, 저작된 링크의 거부)다.
    """
    (kb_a, plane_a, level_a), (kb_b, plane_b, _) = src, dst
    if kind == "verifies" or kb_a == kb_b:
        return False
    ladder_goal = (kind == "derivesFrom" and kb_a == KB_VV and kb_b == KB_DEV
                   and plane_a == "requirement" and plane_b == "requirement" and level_a == "functional")
    return not ladder_goal


# 수준 허용표의 단일 정의 위치 — `defs/kb.bzl` 의 `LEVELS`·`RESIDENCY` 리터럴이다 (M1 단일 정의 위치, 2026-09-26).
# Starlark 는 파일을 읽지 못하므로 표는 Starlark 쪽에 있어야 하고, 파이썬은 그 리터럴을 읽어 파생한다.
# 파생처는 둘이다 — `tools/metrics.py` 의 거주 위반 지표와 `tools/validate.py` 의 게이트 `residency`
# (shape `residency-shapes.ttl` 이 이 표와 같은지 판정한다).
_BZL_RESIDENCY = re.compile(r"^\s*RESIDENCY\s*=\s*\{(.*?)^\}", re.M | re.S)


def load_residency(path: str | Path) -> tuple[list[str], list[str], dict[str, list[str]]]:
    """`defs/kb.bzl` 의 `PLANES`·`LEVELS`·`RESIDENCY` 를 읽는다 — (지식 종류 순서, 수준 순서, 지식 종류 → 허용 수준들).

    `PLANES`·`LEVELS` 리터럴은 `tools/chunk2kg.py` 의 `load_plane_level_state` 를 그대로 불러 쓴다 — 리터럴 읽기
    함수(정규식 + `ast.literal_eval`)의 단일 정의 위치를 하나로 모은 것이다(`chunk2kg`가 rdflib 없이 타깃마다 돌아 이
    모듈을 반대로 import할 수 없으므로 방향은 이쪽에서만 간다, `weave`·`extract_refs`가 `chunk2kg.py` 를 srcs 로
    끌어 쓰는 것과 같은 방식). `RESIDENCY` 표는 이 파일이 단일 정의 위치인 채로 남는다 — `LEVELS`·`PLANES` 만 참조하는 값
    치환이라 그 값을 chunk2kg 에서 받아 여기서 마무리한다. 표를 못 읽으면 ValueError — 판정 불가지 통과가 아니다.
    """
    import ast

    text = Path(path).read_text(encoding="utf-8")
    planes, levels, _states = load_plane_level_state(path)
    body = _BZL_RESIDENCY.search(text)
    if not body:
        raise ValueError(f"{path}: RESIDENCY 표를 찾을 수 없다")
    src = re.sub(r"#[^\n]*", "", body.group(1))  # Starlark 주석 제거 — 값 안에 # 을 쓰지 않는다
    for name, value in {"LEVELS": levels, "PLANES": planes}.items():
        src = re.sub(rf"(?<![\w\"']){name}(?![\w\"'])", repr(value), src)
    table = ast.literal_eval("{" + src + "}")
    return planes, levels, {p: list(v) for p, v in table.items()}

# 온톨로지 모듈이 "정의"로 간주되는 타입 (2.3절 경계 규칙, 2.5절 정의 완전성)
DEFINING_TYPES = (
    OWL.Class,
    OWL.ObjectProperty,
    OWL.DatatypeProperty,
    OWL.AnnotationProperty,
    OWL.NamedIndividual,
    RDFS.Class,
    RDF.Property,
)


def load_graph(path: str | Path) -> Graph:
    """TTL 파일 하나를 파싱한다. 파싱 실패는 그 자체가 게이트 실패다."""
    g = Graph()
    g.parse(str(path), format="turtle")
    return g


def load_merged(paths: list[str]) -> tuple[Graph, dict[str, Graph]]:
    """파일별 그래프와 병합 그래프를 함께 돌려준다.

    모듈 경계 검사(2.3절)는 파일별 그래프가, SHACL·추론은 병합 그래프가 필요하다.
    """
    per_file: dict[str, Graph] = {}
    merged = Graph()
    for p in paths:
        g = load_graph(p)
        per_file[p] = g
        merged += g
    return merged, per_file


def defined_terms(g: Graph):
    """그래프가 정의하는 agt: 용어(클래스·속성·개체)의 집합."""
    terms = set()
    for t in DEFINING_TYPES:
        for s in g.subjects(RDF.type, t):
            if isinstance(s, URIRef) and str(s).startswith(str(AGT)):
                terms.add(s)
    return terms


def is_well_known(iri: str) -> bool:
    return any(iri.startswith(p) for p in WELL_KNOWN_PREFIXES)


# ══ 값 어휘와 종료 코드와 면제 ════════════════════
# ODD 식의 상한, 실패 종류를 가르는 종료 코드, 게이트 면제 선언이 이 장이다.

# ── OpenODD 식의 상한 — odd2kg 가 agt:conditionValue 에 "<INCLUDE_…> <종류>: <식>" 으로 적는다 (tools/odd2kg.py NUM·RANGE) ──
# Range `[a .. b] unit` 의 b, UpperBound `<= n unit` 의 n, `< n unit` 은 n 미만이라 정수면 n-1. LowerBound·Equal(범주)·unknown 은 상한이 없다
_ODD_RANGE = re.compile(r"\[\s*(-?\d+(?:\.\d+)?)\s*\.\.\s*(-?\d+(?:\.\d+)?)\s*\]")
_ODD_UPPER = re.compile(r"(?<![\w<>=])(<=?)\s*(-?\d+(?:\.\d+)?)")


def odd_upper_bound(value: str) -> int | None:
    """agt:conditionValue 문자열의 정수 상한. 식이 상한을 갖지 않거나 정수가 아니면 None — 호출자가 EXIT_CONFIG 로 다룬다."""
    m = _ODD_RANGE.search(value)
    if m:
        hi = m.group(2)
    else:
        m = _ODD_UPPER.search(value)
        if not m:
            return None
        hi = m.group(2)
    if not re.fullmatch(r"-?\d+", hi):
        return None
    n = int(hi)
    return n - 1 if (not _ODD_RANGE.search(value) and m.group(1) == "<") else n


# ── 종료 코드 — 실패 종류를 구분한다 (agrtls-practices-review-2026-09-12 A) ──────────────────
# 판정 실패 / 설정·입력 문제 / 미실행을 하나의 1 로 뭉개지 않는다. **SKIP 은 PASS 가 아니다** —
# 입력이 0건이라 검사가 돌지 않은 것은 통과가 아니라 미실행이다. 모든 게이트·뷰 도구가 같은 상수를 쓴다.
EXIT_OK = 0
EXIT_FAIL = 1      # 판정 실패 — 산출물을 고친다
EXIT_CONFIG = 2    # 설정·입력 문제 — 파일 없음·인자 오류·파싱 불가. 배선을 고친다
EXIT_SKIP = 3      # 검사가 실행되지 않음 — 입력 0건 등. 통과로 세지 않는다


# ── 면제 선언 (docs/waivers.md, agrtls-practices-review-2026-09-12 C) ──────────────────────
# "오탐은 침묵이 아니라 선언으로": 코드 속 면제 대신 표 하나. 도구는 면제 대상을 집계에서 빼되 목록에 남긴다.
WAIVER_COLUMNS = ("게이트 id", "대상", "축", "사유", "판정자", "날짜")
WAIVER_AXES = ("파일", "stem", "상태")


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def load_waivers(path: str | Path) -> list[dict]:
    """docs/waivers.md 의 표를 읽는다 → [{gate, targets, axis, reason, judge, date, line}].

    헤더가 WAIVER_COLUMNS 와 다르거나 축이 WAIVER_AXES 밖이면 ValueError, 파일이 없으면 FileNotFoundError —
    둘 다 설정 문제(EXIT_CONFIG)이지 판정 실패가 아니다. `대상` 은 ` · ` 로 구분된 여러 값.
    """
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"{path}: waiver 표가 없다")
    header_seen, out = False, []
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.lstrip().startswith("|"):
            continue
        cells = _cells(line)
        if not header_seen:
            if tuple(cells) != WAIVER_COLUMNS:
                raise ValueError(f"{path}:{n}: waiver 표의 열은 | {' | '.join(WAIVER_COLUMNS)} | 여야 한다 — 실제 {cells}")
            header_seen = True
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells) or tuple(cells) == WAIVER_COLUMNS:
            continue
        if len(cells) != len(WAIVER_COLUMNS):
            raise ValueError(f"{path}:{n}: 열이 {len(cells)}개다 (필요 {len(WAIVER_COLUMNS)})")
        gate, targets, axis, reason, judge, date = (c.strip("`") for c in cells)
        if axis not in WAIVER_AXES:
            raise ValueError(f"{path}:{n}: 축 {axis!r} 는 {'|'.join(WAIVER_AXES)} 중 하나여야 한다")
        out.append({"gate": gate, "axis": axis, "reason": reason, "judge": judge, "date": date, "line": n,
                    "targets": [t.strip().strip("`") for t in re.split(r"\s*·\s*", targets) if t.strip()]})
    if not header_seen:
        raise ValueError(f"{path}: waiver 표가 없다")
    return out


def _target_matches(declared: str, target: str, axis: str) -> bool:
    if axis == "파일":
        t = Path(target).as_posix()
        return t == declared or t.endswith("/" + declared)  # 루트 상대 경로 또는 그 접미(절대 경로로 불렸을 때)
    return declared == target


def waived(waivers: list[dict], gate_id: str, target: str, axis: str) -> bool:
    """게이트 `gate_id` 에서 `target` 이 `axis` 축으로 면제 선언됐는가."""
    return any(w["gate"] == gate_id and w["axis"] == axis and any(_target_matches(d, target, axis) for d in w["targets"])
               for w in waivers)


# ══ 단위 지식 본문의 형식 규칙 ════════════════════
# 결정의 역할 표지·본문 슬롯·주석의 형식·산문 문체·빈 값과 첨가와 목록이 이 장이다. 게이트 여섯의 원본이다.

# ── 결정의 역할 표지 (STYLEGUIDE §4, 게이트 id `decision-role` — chunk_lint) ────────────────────────────────
# type: decision 인 .md 의 본문 첫 산문 줄은 굵은 역할 표지로 시작한다. 파일 stem 이 표지를 정하고, stem 이 역할 이름이
# 아닌 결정 파일은 받지 않는다 — 단일 파일 꼴은 마지막 시나리오가 세 항목으로 나뉘어 0건이 됐다(유저 답 Q-0061 Q147-a). 표지와 한정어("**대안 없음**"·"**대안 — 미확정**"·"**대안(미해결)**")의
# 판정은 방출과 같은 `body_slot_mark`(chunk2kg) 하나다 (p4-slot-marker-by-position) — 첫 실행(2026-09-13) 대안 21/187 이 한정어
# 형태였고 그것은 "대안 없음"을 기록하라는 규칙(노트 7.4절)의 이행이지 표지 누락이 아니다 (p6-mass-fail-suspects-the-rule).
# 넷째 `conventions` 는 선택 규약이다 (p4-convention-slot, 유저 답 Q22-b) — 있으면 첫 산문 줄이 **규약** 이고 셋의 검사는 그대로다
DECISION_ROLE_MARKERS = {"conclusion": "결론", "rationale": "근거", "alternatives": "대안", "conventions": "규약"}
# V&V 시나리오의 역할 표지 (결정 p8-scenario-authoring) — 시나리오는 `decision`(vv) 복합체이고 결론·근거·대안이 각각
# 자극·요인·배제 자극이다. 표지 낱말만 갈리고 슬롯은 결정의 셋 그대로다(SCENARIO_ROLE_TO_DECISION_SLOT) — 그래서
# shape 는 결정의 본문 틀(decision-body-shapes.ttl)에 대안 셋을 더한 것이고 새 틀이 아니다.
# 파일명 규약은 `<슬러그>-stimulus.md`·`<슬러그>-factors.md`·`<슬러그>-excluded.md` 이고 선언 단위 지식(타깃 이름)은 stimulus 다.
# **규약이 걸리는 자리를 V&V 시나리오 패키지로 한정한다** — 접미만 보면 옛 결정 트리에 있던 결정(후속은 p8-defect-factor-taxonomy)
# 의 stem 이 `-factors` 로 끝나 표지가 결론에서 요인으로 뒤바뀐다(측정). 시나리오 실체의 패키지는 kb/vv/scenario 다.
SCENARIO_DIR = "scenario"  # gen_build.VV_PKGS 의 키 — V&V 시나리오 실체의 패키지 이름
SCENARIO_ROLE_MARKERS = {"stimulus": "자극", "factors": "요인", "excluded": "배제 자극"}
SCENARIO_ROLE_TO_DECISION_SLOT = {"자극": "결론", "요인": "근거", "배제 자극": "대안"}
# 부류 셋을 한 파일에 담은 단일 파일 시나리오(이행기의 꼴)는 받지 않는다. 그 꼴의 마지막 항목 risk-grade-scale 이 2026-10-24
# 세 항목으로 나뉜 뒤 결론 표지로 떨어지는 기본값을 지웠다(유저 답 Q-0061 Q147-a) — 받아들이는 꼴이 줄었고 검사는 좁아졌다.


# ── 본문 슬롯 표지 집합의 정합성 (STYLEGUIDE §4, 2026-09-29 — 표지가 늘어날 때 겹침을 보는 규칙이 없던 공백을 메운다) ──
# 단일 정의 위치는 하나(chunk2kg.BODY_SLOT_MARKERS)이지만 표지를 **늘리는** 사람이 그 파일만 보고 기존 표지와 겹치는지
# 확인할 방법이 없었다 — 어제 자극·요인·배제 자극을 더하면서 본문 중간의 "요인 분류"·"요인별로" 같은 굵은 강조가
# 슬롯으로 잘못 방출된 사고(2026-09-29 측정)가 그 공백의 증거다. 이 검사는 자리 판정(_body_slot_at_field_head)이
# 아니라 **표지 낱말 집합 자체**의 두 위험을 본다 — chunk2kg 를 매번 import 하는 도구(kb_lib 의 모든 소비자)가
# 로드 시점에 자동으로 돈다(단일 정의 위치의 방어, import 부작용).
#   1. 중복 등록 — 같은 표지 낱말이 튜플에 두 번 있으면 실수로 다시 추가한 것이다.
#   2. 접두 겹침 — 표지 A 가 다른 표지 B 의 문자열 **접두**이면(B.startswith(A)), `_body_slot_at_field_head` 의
#      startswith 매칭이 자리가 같을 때 어느 표지가 이기는지 BODY_SLOT_MARKERS 의 등록 순서에 기대게 된다 — 그
#      순서 의존은 다음 표지 추가마다 다시 사고를 낼 수 있는 잠복 결함이다.
# 측정(2026-09-29): 현재 20개 표지는 둘 다 통과한다. `자극` 은 `배제 자극` 의 **부분 문자열**이지만 `배제 자극` 이
# `배제`로 시작해 `자극`으로 시작하지 않으므로(접두 아님) 위반이 아니다 — `_body_slot_at_field_head` 의 매칭이
# 자리(줄 머리·불릿·` · ` 다음)로 이미 걸러 `배제 자극` 줄에서 `자극` 이 별도로 잡히지 않는다. 이 검사는 그 사실을
# 로드 시점에 **단정**해 둔다 — 다음에 표지를 늘릴 때 접두 관계가 생기면 이 자리에서 바로 죽는다.
def validate_body_slot_markers(markers: tuple[str, ...]) -> None:
    """표지 집합의 중복·접두 겹침을 검사한다. 위반이면 ValueError로 죽는다(로드 시점, 폴백 없음)."""
    seen: dict[str, int] = {}
    for i, m in enumerate(markers):
        if m in seen:
            raise ValueError(f"BODY_SLOT_MARKERS 에 표지 {m!r} 가 중복 등록됐다 (자리 {seen[m]}·{i})")
        seen[m] = i
    for a in markers:
        for b in markers:
            if a != b and b.startswith(a):
                raise ValueError(
                    f"BODY_SLOT_MARKERS 의 표지 {a!r} 가 다른 표지 {b!r} 의 접두다 — "
                    f"줄 머리 매칭이 등록 순서에 기대게 된다. 표지를 다시 고른다"
                )


validate_body_slot_markers(BODY_SLOT_MARKERS)


def decision_role_marker(path) -> str:
    """파일 경로가 요구하는 역할 표지 — 시나리오 패키지의 세 접미가 자극·요인·배제 자극, 결정 부분 파일의 stem 이 결론·근거·대안·규약이다.
    그 밖의 파일명은 빈 문자열이다 — 역할 이름 밖의 결정 파일이고 게이트 `decision-role` 이 거부한다."""
    p = Path(path)
    if p.parent.name == SCENARIO_DIR:
        for suffix, mark in SCENARIO_ROLE_MARKERS.items():
            if p.stem.endswith("-" + suffix):
                return mark
    return DECISION_ROLE_MARKERS.get(p.stem, "")


# ── 주석의 형식 (STYLEGUIDE §4 annotation, 결정 p7-commentary-form — 게이트 id `blocking-comment`: chunk_lint) ────────────
# annotation 단위 지식은 주석이다. 첫 줄이 `<라벨> (<장식>): <요지>` 이고 이어서 줄 머리 슬롯 넷(대상·본문·제안·해소)이 온다.
# 라벨 일곱과 장식 셋의 표기 원천은 Conventional Comments 이고 해소 셋은 결정이 정했다 — 셋 다 닫힌 어휘다.
# **게이트 효과는 하나뿐이다.** `issue (blocking)` 이면서 `해소: 열림` 인 주석이 있으면 게이트가 막는다. 그 밖의 조합은
# 기록이고 막지 않는다. 형식(첫 줄 꼴·닫힌 어휘·본문 문장 상한)은 shape(review-comment-body-shapes.ttl)가 보고,
# 이 한 조건만 chunk_lint 가 본다 — 판정 도구는 해소 상태의 존재만 보고 이유의 내용을 보지 않는다 (p5-verification-tools-per-plane).
# 값 어휘의 단일 정의 위치는 여기다. chunk2kg 는 rdflib 없이 타깃마다 돌므로 같은 문자열을 getattr 폴백으로 갖는다 (LINK_STATE_* 와 같은 형태)
COMMENT_LABELS = ("praise", "nitpick", "suggestion", "issue", "question", "thought", "chore")
COMMENT_DECORATIONS = ("blocking", "non-blocking", "if-minor")
COMMENT_RESOLUTIONS = ("열림", "해소", "기각")
COMMENT_SLOTS = ("대상", "본문", "제안", "해소")  # 줄 머리 `키워드: 값` 슬롯 — chunk2kg.BODY_SLOT_KEYWORDS 가 표지로 읽는다
COMMENT_OPEN = COMMENT_RESOLUTIONS[0]            # 아직 해소되지 않은 상태
COMMENT_BLOCKING = (COMMENT_LABELS[3], COMMENT_DECORATIONS[0])  # 막는 (라벨, 장식) 쌍 — issue (blocking)
COMMENT_MAX_SENTENCES = 4                        # 본문 슬롯의 문장 상한 — shape 의 sh:maxInclusive 와 같은 값


# ── 산문 문체 (STYLEGUIDE §0 "산문은 단정 서술형", 유저 결정 2026-09-13) ──────────────────────────
# 판정 가능한 것만 게이트 `prose`(chunk_lint·doccheck)다 — 경어·비격식 종결과 산문의 감탄. 판단이 필요한 것(추측·구어)은
# consistency ⑦ 보고다 (p6-mass-fail-suspects-the-rule: 오탐 0 이 게이트의 조건). 코드·따옴표·주석 안은 산문이 아니므로
# prose_segments 가 먼저 뺀다. 표 셀과 불릿은 산문이다 — 경어체는 어디서든 금지다.
# 문장 끝의 경어·비격식 종결 — 뒤에 . ! ? ) " 공백 또는 줄끝. 합쇼체 "…ㅂ니다/습니다"(합니다·됩니다·입니다·있습니다)는
# 받침 ㅂ 음절 + "니다" 로 잡는다 — "습" 도 받침 ㅂ 이다. 그냥 "니다" 로 넓히면 평서형 "아니다"(받침 없음)가 오탐이다 (첫 실행 70건 전부)
_HANGUL_B_FINAL = "".join(chr(0xAC00 + i) for i in range(11172) if i % 28 == 17)  # 종성 ㅂ 인 음절 399자
PROSE_FORBIDDEN_ENDINGS = re.compile(r"(?:[" + _HANGUL_B_FINAL + r"]니다|십시오|세요|해요|예요|이에요|죠|네요|군요|어요|아요)(?=[.!?)\"\s]|$)")
# 산문의 느낌표 — `!=`(부등)·`![`(이미지)는 제외. 코드·따옴표·`<!--` 는 prose_segments 가 이미 뺐다
PROSE_EXCLAMATION = re.compile(r"!(?![=\[])")
# 보고용 — 추측 표현과 구어 후보. `되게`·`진짜`는 정상 용법("…되게 한다", "진짜 결함")이 많아 넣지 않는다
PROSE_HEDGES = re.compile(r"것 같|듯하|듯싶|아닐까|않을까|수도 있|아마도|아마 ")
PROSE_COLLOQUIAL = re.compile(r"근데|그냥|좀|엄청|뭔가|약간")
# 문장 끝의 대리(consistency ⑦ 대시 밀도의 분모) — 둘 중 하나: 마침표 뒤에 공백·줄끝·`|`·`)`·닫는 따옴표(굵게 `**` 는 사이에
# 와도 된다; "4.13절" 처럼 숫자·글자가 이어지면 마침표가 아니다), 또는 마침표 없는 종결 "다" 뒤에 `|`(표 셀)·`)`·닫는 따옴표·줄끝.
# 측정(2026-09-13, 살아 있는 단위 지식 621): "다." 만 세면 209건 > 1.0, 종결 "다" 기반으로 넓혀도 130건 — 명사형 종결("기각."·
# "…시점.")과 "…다 (10.3절)." 의 인용 괄호를 놓쳐 대안 양식("**대안** — X 안. 기각 — Y다 (절).")이 전부 걸렸다(대리의
# 결함, p6-mass-fail-suspects-the-rule). 마침표 종결을 세면 28건이고 대안 양식은 빠진다
PROSE_SENTENCE_END = re.compile(r"(?:다(?=\**\s*(?:[|)\"”」'’]|$))|\.(?=\**(?:[|)\"”」'’\s]|$)))")
# 라벨 대시 — 줄·불릿·번호·표 셀 첫머리에서 종결(`다`·`.`) 없는 짧은 라벨(≤40자; 코드 스팬이 지워져 비어 있어도 된다) 바로
# 뒤의 첫 " — " ("**결론** — …", "- **테스트 케이스 저장소** — …", "| 결정 | `d-…` — 결론…", "- 답하는 질문 — …"). 절을 이어 붙인
# 대시가 아니라 구조적 구분자라 대시 밀도의 분자에서 뺀다 — 라벨 대시를 세면 표·불릿 중심 단위 지식이 상위를 차지했다(28건 중 상위
# 전부). 절 끝 "…한다 — " 는 `다` 로 끝나므로 라벨이 아니다
PROSE_LABEL_DASH = re.compile(r"(?:^|\|)[ \t]*(?:[-*+][ \t]+|\d+[.)][ \t]+)?(?:[^—|.\n]{0,40}?[^다\s—|.\n])?[ \t]*—[ \t]")

_MD_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_MD_CODE_SPAN = re.compile(r"(`+)(.+?)\1")
# 따옴표 안 — 같은 줄에서 짝이 맞는 것만 뺀다. 홑따옴표는 영문 소유격·축약(it's)을 피하려고 앞뒤가 영숫자가 아닌 것만 짝으로 본다
_MD_QUOTED = re.compile(r"\"[^\"]*\"|“[^”]*”|「[^」]*」|(?<![A-Za-z0-9])'[^']*'(?![A-Za-z0-9])|(?<![A-Za-z0-9])‘[^’]*’(?![A-Za-z0-9])")


def prose_segments(text: str) -> list[tuple[int, str]]:
    """(줄 번호, 산문 조각) — frontmatter·코드 펜스·코드 스팬·HTML 주석·따옴표 안을 뺀 나머지.

    표 셀·불릿·제목은 산문으로 남긴다. 뺀 자리는 공백 하나로 메워 앞뒤 낱말이 붙지 않게 한다. 빈 조각은 내지 않는다.
    """
    lines = text.splitlines()
    start = 0
    if lines and lines[0].strip() == "---":
        try:
            start = lines[1:].index("---") + 2
        except ValueError:
            start = 0
    out: list[tuple[int, str]] = []
    fence: str | None = None
    in_comment = False
    for i, line in enumerate(lines[start:], start=start + 1):
        if in_comment:
            if "-->" not in line:
                continue
            in_comment = False
            line = line.split("-->", 1)[1]
        m = _MD_FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            continue
        if m:
            fence = m.group(1)
            continue
        while "<!--" in line:
            head, _, tail = line.partition("<!--")
            if "-->" in tail:
                line = head + " " + tail.split("-->", 1)[1]
            else:
                in_comment = True
                line = head
        line = _MD_CODE_SPAN.sub(" ", line)
        line = _MD_QUOTED.sub(" ", line)
        if line.strip():
            out.append((i, line))
    return out


def _around(seg: str, start: int, end: int, width: int = 24) -> str:
    return seg[max(0, start - width):end + width].strip()


def check_prose(path: str | Path, text: str, waivers: list[dict] | None = None):
    """산문 문체 검사 → (errors, hedges, colloquial). 각 원소는 (줄 번호, 내용).

    errors 는 게이트(경어·비격식 종결, 산문의 느낌표) — waivers.md 에 게이트 id `prose`(축 파일)로 면제된 파일이면 비운다.
    hedges(추측 표현)·colloquial(구어 후보)은 보고용이고 면제와 무관하다 — 판정은 사람 몫이다.
    """
    errors: list[tuple[int, str]] = []
    hedges: list[tuple[int, str]] = []
    colloquial: list[tuple[int, str]] = []
    for ln, seg in prose_segments(text):
        for m in PROSE_FORBIDDEN_ENDINGS.finditer(seg):
            errors.append((ln, f'경어·비격식 종결 "…{m.group(0)}" — 평서형 "…다"로 쓴다 (STYLEGUIDE §0): {_around(seg, m.start(), m.end())}'))
        for m in PROSE_EXCLAMATION.finditer(seg):
            errors.append((ln, f"산문의 느낌표 — 감탄을 쓰지 않는다 (STYLEGUIDE §0): {_around(seg, m.start(), m.end())}"))
        for m in PROSE_HEDGES.finditer(seg):
            hedges.append((ln, m.group(0).strip()))
        for m in PROSE_COLLOQUIAL.finditer(seg):
            colloquial.append((ln, m.group(0)))
    if errors and waivers and waived(waivers, PROSE_GATE, str(path), "파일"):
        errors = []
    return errors, hedges, colloquial


# ── 빈 값·첨가·목록 (명세 문서 작성 규격 4.1·4.3·9.4, 유저 승인 2026-09-22 — 결정 p4-three-empty-values) ─────
# 세 빈 값은 서로 다른 사실이다. 하나로 합치면 검토하고 비운 자리·해당하지 않는 자리·답을 기다리는 자리가 같은 모양이
# 되어 감사가 셋을 가르지 못한다. 생성 문서 규약의 NONE_MARK 는 이 셋의 첫 값이고 단일 정의 위치는 여기 하나다 (STYLEGUIDE §7).
EMPTY_REVIEWED = "없음"            # 찾아봤고 없다 — 다음 행동이 없다
EMPTY_NOT_APPLICABLE = "해당 없음"  # 이 항목에는 적용되지 않는다 — 다음 행동이 없다
EMPTY_UNDECIDED = "미확정"          # 아직 모른다 — 미결로 집계되고 답이 오면 채운다
EMPTY_VALUE = (EMPTY_REVIEWED, EMPTY_NOT_APPLICABLE, EMPTY_UNDECIDED)
# 세 값 밖의 빈 값 표기 — 보고용이다. `미정의`(undefined)는 빈 값이 아니라 낱말이라 뺀다. 따옴표·코드 스팬 안은
# prose_segments 가 이미 뺐으므로 규칙 자신을 인용한 문장(결정 p4-three-empty-values)은 잡히지 않는다
EMPTY_VALUE_REJECTED = re.compile(r"(?<![A-Za-z])[Nn]/[Aa](?![A-Za-z])|(?<![A-Za-z])TBD(?![A-Za-z])|미정(?!의)")
EMPTY_DASH_CELL = re.compile(r"[-–—]")  # 단독 대시로 비운 표 셀 — 헤더·구분 행 뒤의 셀에만 적용한다 (G14 와 같은 규칙)
# 메타 문장 — 슬롯의 질문에 답하지 않고 문서의 구조를 안내하는 문장. 좁게 시작한다: 오탐이 하나 나오면 보고 전체가
# 무시되기 때문이다 (p6-mass-fail-suspects-the-rule). "요약하면"·"참고로" 같은 접속 부사는 정상 용법과 가르기
# 어려워 넣지 않는다. 여기 있는 넷은 뒤따르는 내용을 예고할 뿐 자기 자신이 주장이 아니다
PROSE_META = re.compile(r"다음과 같다|(?:이|아래) (?:절|장|문서|청크|표)에서는|아래에서 (?:설명한다|다룬다|기술한다)|(?:앞서|앞에서) (?:말했|언급했|설명했)")
# 채움 문구 — 빈 값을 피하려고 슬롯을 때우는 문장. 세 빈 값과 다르다: `없음` 은 규칙이 요구하는 값이고 채움은 값이
# 아닌 문장이다. 측정 위반 0 이므로 제안 9.4절의 예시 형태를 그대로 옮긴다
PROSE_FILLER = re.compile(r"특이사항(?:은)? 없|일반적[인이] (?:방식|방법)을? (?:따른다|쓴다)|추후 (?:결정한다|정한다|보완한다|채운다)")
# 목록 규칙 (4.3절) — 상한 셋과 항목 정규식. 순서 목록의 번호는 모든 항목이 `1.` 이고 번호는 렌더러가 매긴다
LIST_MAX_ITEMS = 9
LIST_MAX_DEPTH = 2
# 항목 길이는 소스 줄이 아니라 글자로 잰다 — 이 저장소는 산문을 110~120자에서 손으로 접어 소스 줄과 렌더 줄이 다르다.
# 240 = 120자 × 2줄 (STYLEGUIDE §0, 결정 p4-slot-answers-one-question; 유저 승인 2026-09-22)
LIST_MAX_ITEM_CHARS = 240
MD_LIST_ITEM = re.compile(r"^(\s*)(?:[-*+]|(\d+)[.)])(?:\s+|$)")
# 게이트 id — 보고(consistency ⑧·⑨)와 게이트(chunk_lint)가 같은 이름을 쓴다. docs/waivers.md 가 이 이름으로 면제를 선언하고
# (축 `파일`), 면제된 항목은 집계에서 빼되 목록에는 남긴다. 축을 셋으로 가르는 까닭은 규약의 원본이 둘이기 때문이다 —
# 메타 문장·채움은 p4-slot-answers-one-question, 빈 값 표기는 p4-three-empty-values, 목록 규칙은 두 결정의 4.3절이다
# 살아 있는 단위 지식의 status. 보고와 게이트의 대상 집합이 같아야 수치가 갈리지 않는다 — invalidated·deprecated 는
# 고칠 대상이 아니라 기록이므로 둘 다 제외한다 (나머지 둘은 chunk2kg.STATES)
LIVE_STATES = ("draft", "stable", "suspect")


def check_addition(text: str) -> tuple[list, list, list]:
    """첨가 → (메타 문장, 채움 문구, 빈 값 이상 표기). 각 원소는 (줄 번호, 표현, 인용).

    보고용이다 — 판정은 사람 몫이고 게이트가 아니다. 산문 판정은 prose_segments 안에서만 한다(코드·따옴표는
    산문이 아니다). 표의 단독 대시 셀은 산문 조각에 남지 않으므로 표 블록을 따로 훑는다.
    """
    meta: list[tuple[int, str, str]] = []
    filler: list[tuple[int, str, str]] = []
    empty: list[tuple[int, str, str]] = []
    for ln, seg in prose_segments(text):
        for rx, out in ((PROSE_META, meta), (PROSE_FILLER, filler), (EMPTY_VALUE_REJECTED, empty)):
            for m in rx.finditer(seg):
                out.append((ln, m.group(0).strip(), _around(seg, m.start(), m.end())))
    for block in _gendoc_tables(list(md_lines(text.split("\n")))):
        for ln, line in block[2:]:  # 헤더·구분 행 뒤의 값 행만 본다 — `|---|` 는 구분 행이다
            if any(EMPTY_DASH_CELL.fullmatch(c) for c in _gendoc_cells(line)):
                empty.append((ln, "단독 대시 셀", line.strip()))
    return meta, filler, empty


def check_lists(text: str) -> list[tuple[int, str]]:
    """목록 규칙(4.3절) 위반 → (줄 번호, 근거). 보고용이다.

    보는 것은 손 번호(`2.` 이상)·항목 수·중첩 깊이·항목 길이·빈 항목이다. 같은 문법 형은 기계 판정이 되지 않아
    넣지 않는다. 길이는 **글자**로 잰다 — 항목에 이어지는 들여쓴 연속 줄을 합치고 연속 공백을 하나로 줄인 뒤
    센다. 소스 줄을 세면 손 줄바꿈(110~120자)이 그대로 위반이 되어 규칙이 저작 결함을 가리키지 못한다.
    """
    out: list[tuple[int, str]] = []
    stack: list[list] = []   # 열려 있는 목록 — [들여쓰기, 깊이, 항목 수, 첫 줄]
    item: list | None = None  # 열려 있는 항목 — [첫 줄, 내용 들여쓰기, 글자 조각들]

    def close_item():
        nonlocal item
        if item:
            n = len(" ".join(" ".join(item[2]).split()))
            if n > LIST_MAX_ITEM_CHARS:
                out.append((item[0], f"목록 항목이 {n}자다 — 항목당 {LIST_MAX_ITEM_CHARS}자 이하로 쓰고 넘으면 별도 블록으로 나눈다"))
        item = None

    def close_lists(indent: int):
        while stack and stack[-1][0] > indent:
            _, _, count, first = stack.pop()
            if count > LIST_MAX_ITEMS:
                out.append((first, f"목록 항목이 {count}개다 — {LIST_MAX_ITEMS}개 이하로 쓰고 넘으면 블록을 나눈다"))

    for ln, line in md_lines(text.split("\n")):
        m = MD_LIST_ITEM.match(line)
        if m:
            close_item()
            indent = len(m.group(1))
            close_lists(indent)
            if not stack or stack[-1][0] < indent:
                stack.append([indent, len(stack) + 1, 0, ln])
            stack[-1][2] += 1
            if stack[-1][1] > LIST_MAX_DEPTH:
                out.append((ln, f"목록 중첩이 {stack[-1][1]}단계다 — {LIST_MAX_DEPTH}단계 이하로 쓰고 넘으면 블록을 나눈다"))
            if m.group(2) and m.group(2) != "1":
                out.append((ln, f"손 번호 `{m.group(2)}.` — 순서 목록의 항목은 모두 `1.` 로 쓰고 번호는 렌더러가 매긴다"))
            if not line[m.end():].strip():
                out.append((ln, f"빈 목록 항목 — 항목이 없으면 목록을 두지 않고 `{EMPTY_REVIEWED}` 으로 적는다"))
            item = [ln, m.end(), [line[m.end():]]]
        elif not line.strip():
            close_item()
        elif item is not None and len(line) - len(line.lstrip()) >= item[1]:
            item[2].append(line.strip())
        else:
            close_item()
            close_lists(-1)
    close_item()
    close_lists(-1)
    return sorted(out)


# ══ 그래프 union 과 문서 뷰와 관측 ════════════════════
# 질의·뷰가 읽는 그래프 합집합과 라벨 인터페이스, 문서 뷰의 종류, 실행 기록의 자리가 이 장이다.

# ── 그래프 union 과 라벨 인터페이스 (query · cq 뷰) ────────────────────────────────────────────────
# 활용 도구가 읽는 그래프 — metrics 와 같은 입력(head·참조·시드·카탈로그·복합체·게이트·ODD)에 온톨로지 모듈을 더한 union.
# 경로는 두 뿌리로 푼다 (task 0327 손질 5). **호출 저장소의 지식**(아래 `UNION_GRAPH_PATHS` · 호출 저장소의 온톨로지 확장)은
# 작업 디렉토리 기준이다 — runfiles(현재 디렉토리) → `<뿌리>/bazel-bin` → `<뿌리>` 순이고 뿌리는 `bazel run` 의
# `BUILD_WORKSPACE_DIRECTORY` 다. **이 모듈의 코어**(온톨로지 모듈 · 판정 프로파일 · shape)는 `core_root()` 기준이다 — runfiles
# 에서는 이 모듈의 저장소 디렉토리이고 소스에서 직접 돌리면 이 저장소다. 이 저장소가 루트면 두 뿌리가 같은 파일을 가리키므로
# 실경로로 중복을 뺀다.
# `kb/ontology/module-terms-kg.ttl` 은 용어별 모듈 정보(rdfs:isDefinedBy, //kb/ontology:module_terms)다 — 코어 생성물이라 의존 저장소에서는
# `resolve_path` 의 마지막 자리(코어 뿌리)에서 찾는다 (Q231-a)
UNION_GRAPH_PATHS = ("kg/chunks-kg.ttl", "kg/references-kg.ttl", "kg/base-kg.ttl", "kg/catalog-kg.ttl", "kg/composite-kg.ttl",
                     "kg/gates-kg.ttl", "kb/odd/project-odd.ttl", "kb/ontology/module-terms-kg.ttl")
# 프로젝트 소유 그래프 — 호출 저장소가 자기 것을 만들어야 하는 경로와 그것을 만드는 타깃이다 (Q237-a). 호출 저장소가 코어가 아니면
# `resolve_path` 는 이 경로를 코어 뿌리에서 찾지 않는다 — 2026-11-01 개정 이후 다른 프로젝트는 이 저장소의 지식을 쓰지 않으므로,
# 없으면 이 저장소의 지식으로 조용히 답하지 않고 실패한다. 나머지 union 원소(`kg/gates-kg.ttl` · `kb/odd` 밖의 코어 생성물
# `kb/ontology/module-terms-kg.ttl`)는 코어 공유이고 지금처럼 코어 뿌리 폴백을 한다. 값은 만드는 bazel 타깃이고, 손 시드는 그 파일을
# 내보내는 타깃이다
PROJECT_GRAPH_TARGETS = {
    "kg/chunks-kg.ttl": "//kg:chunks_kg",
    "kg/references-kg.ttl": "//kg:references_kg",
    "kg/base-kg.ttl": "//kg:kg",
    "kg/catalog-kg.ttl": "//kg:kg",
    "kg/composite-kg.ttl": "//kg:kg",
    "kb/odd/project-odd.ttl": "//kb/odd:odd",
    "space/design-space.ttl": "//space:design_space",
}
UNION_GRAPH_GLOBS = ("kb/ontology/**/*-ontology.ttl",)
# IRI 축약 — 표 출력용. rdflib 의 qname 은 로컬부에 `/` 가 있는 단위 지식 IRI(id:chunk/<uuid>)를 만들지 못한다
COMPACT_PREFIXES = ((str(AGT), "agt:"), (str(ID), "id:"), ("http://www.w3.org/ns/prov#", "prov:"),
                    (str(RDFS), "rdfs:"), (str(OWL), "owl:"), (str(RDF), "rdf:"),
                    ("http://www.w3.org/2004/02/skos/core#", "skos:"), ("http://www.w3.org/2001/XMLSchema#", "xsd:"))


# ── 코어와 작업 트리의 두 뿌리 (task 0327 손질 5·6) ────────────────────────────────────────────────
# 이 모듈이 다른 저장소의 Bazel 의존이 되면 도구가 읽는 파일의 뿌리가 둘로 갈린다. 이 모듈이 원본인 T-Box·값 어휘(코어)는
# runfiles 의 이 모듈 디렉토리에 있고, 호출 저장소의 지식은 그 저장소의 작업 트리에 있다. 이 절의 함수가 두 뿌리를 가른다.

def core_root() -> Path:
    """이 모듈의 코어 뿌리 — 이 파일(`<뿌리>/tools/kb_lib.py`)의 두 단계 위다 (task 0327 손질 5).

    심볼릭 링크를 풀지 않는다. runfiles 에서 풀지 않은 경로는 `<runfiles>/<이 모듈의 canonical 이름>/` 이고 거기에는 타깃의
    `data` 로 선언된 코어 파일만 있다. 의존 저장소에서 `bazel run @agentic_knowledge_base//tools:query` 로 돌려도 이 뿌리는
    이 모듈을 가리키고, 호출 저장소의 작업 트리(`BUILD_WORKSPACE_DIRECTORY`)는 가리키지 않는다.
    """
    return Path(__file__).absolute().parent.parent


def workspace_root() -> Path:
    """호출 저장소의 뿌리 — `bazel run` 이 주는 `BUILD_WORKSPACE_DIRECTORY`, 없으면 현재 디렉토리다 (task 0327 손질 5)."""
    return Path(os.environ.get("BUILD_WORKSPACE_DIRECTORY") or ".")


def core_path(rel: str, root: Path | None = None) -> Path:
    """코어 파일의 경로 — 이 모듈의 뿌리(`core_root`)에 있으면 그것, 없으면 호출 저장소의 뿌리 아래다 (task 0327 손질 5).

    판정 프로파일·shape 처럼 이 모듈이 원본인 T-Box 파일의 자리다. 뒤의 자리는 소스에서 직접 돌리는 경우의 것이다.
    """
    cand = core_root() / rel
    if cand.exists():
        return cand
    return (root if root is not None else workspace_root()) / rel


def default_residency() -> str:
    """`--residency` 의 기본값 — 이 모듈의 `defs/kb.bzl` 이다 (task 0327 손질 6). `gates_bzl_path` 와 같은 탐색을 쓴다."""
    try:
        return str(gates_bzl_path())
    except FileNotFoundError:
        return str(workspace_root() / "defs" / "kb.bzl")


# ── 그래프 union 의 적재 ────────────────────────────────────────────────

def is_core_workspace(root: Path) -> bool:
    """호출 저장소의 뿌리가 이 모듈의 코어인가 (Q237-a). `root` 의 실경로를 코어 뿌리의 두 표기와 비교한다.

    하나는 `core_root()` 의 실경로다 — `bazel test` 처럼 뿌리가 runfiles 의 이 모듈 디렉토리(현재 디렉토리)인 경우다. 다른 하나는 이
    파일의 실경로(runfiles 의 링크를 푼 소스)의 두 단계 위다 — 이 저장소에서 `bazel run`(뿌리가 `BUILD_WORKSPACE_DIRECTORY`)이나
    `python3 tools/…` 로 돌린 경우다. 의존 저장소에서는 둘 다 그 저장소의 뿌리와 다르다 — 이 모듈은 외부 저장소 디렉토리에 있다.
    """
    ws = os.path.realpath(root)
    return ws in (os.path.realpath(core_root()), os.path.dirname(os.path.dirname(os.path.realpath(__file__))))


def resolve_path(path: str, root: Path) -> Path | None:
    """워크스페이스 상대 경로를 runfiles(현재 디렉토리) → bazel-bin → 소스 → 이 모듈의 코어 순으로 찾는다. 없으면 None (호출자가 EXIT_CONFIG).

    마지막 자리는 의존 저장소가 자기 그래프를 두지 않은 코어 생성물(`kg/gates-kg.ttl`)의 것이다 — 타깃의 `data` 로 선언돼
    runfiles 에 놓인 것만 거기 있다. 프로젝트 소유 경로(`PROJECT_GRAPH_TARGETS`)는 뿌리가 코어가 아니면(`is_core_workspace`) 코어에서
    찾지 않는다 — 마지막 자리를 빼고, 현재 디렉토리가 코어 뿌리(runfiles 의 이 모듈 디렉토리)이면 첫 자리도 뺀다 (Q237-a).
    """
    cands = [Path(path), root / "bazel-bin" / path, root / path, core_root() / path]
    if path in PROJECT_GRAPH_TARGETS and not is_core_workspace(root):
        cands = cands[1:3] if os.path.realpath(".") == os.path.realpath(core_root()) else cands[:3]
    for cand in cands:
        if cand.is_file():
            return cand
    return None


def missing_graph_message(path: str, root: Path) -> str:
    """그래프 파일이 없을 때의 메시지 — 무엇이(경로) 어느 뿌리에 없고 어느 타깃이 만드는지 적는다 (Q237-a)."""
    target = PROJECT_GRAPH_TARGETS.get(path)
    if target is not None and not is_core_workspace(root):
        return (f"{path}: 이 저장소의 단위 지식 그래프가 없다 — 찾은 뿌리 {os.path.realpath(root)} (runfiles · bazel-bin · 소스). "
                f"`bazel build {target}` 으로 만든다. 코어(agentic_knowledge_base)의 지식으로 대신하지 않는다 (Q237-a)")
    return f"{path}: 그래프 파일이 없다 — bazel build //kg:chunks_kg //kg:references_kg //kg:gates_kg //kb/odd:odd //kb/ontology:module_terms"


def resolve_glob(pattern: str, root: Path) -> list[Path]:
    """재귀 glob 을 같은 순서로 찾는다 — 첫 번째로 파일이 나오는 뿌리의 결과만.

    bazel-bin 아래의 `*.runfiles/` 사본은 뺀다 — 테스트마다 같은 원본이 복제돼 한 파일이 여러 번 적재되고, 빈 노드(owl:Restriction)를
    가진 파일은 적재마다 다른 노드가 되어 질의 행이 중복된다 (CQ-36 첫 실행 2026-09-18: 7행이 13행으로). IRI 트리플만 있는 파일은
    중복 적재가 결과를 바꾸지 않아 드러나지 않았다.
    """
    import glob as _glob
    for base in (Path("."), root / "bazel-bin", root):
        found = sorted(Path(p) for p in _glob.glob(str(base / pattern), recursive=True)
                       if not any(part.endswith(".runfiles") for part in Path(p).parts))
        if found:
            return found
    return []


def resolve_core_glob(pattern: str, root: Path) -> list[Path]:
    """코어와 호출 저장소의 재귀 glob 합 — 코어(`core_root`)의 결과에 호출 저장소(`resolve_glob`)의 결과를 더하고 실경로로 중복을 뺀다.

    온톨로지는 코어 어휘와 의존 저장소의 확장 모듈이 함께 쓰여야 한다 (task 0327 손질 5). 코어 뿌리 밑의 runfiles 사본은 빼지 않는다 —
    거기가 runfiles 자체이기 때문이다.
    """
    import glob as _glob
    out: list[Path] = []
    seen: set[str] = set()
    core = sorted(Path(p) for p in _glob.glob(str(core_root() / pattern), recursive=True))
    for f in core + resolve_glob(pattern, root):
        key = os.path.realpath(f)
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out


def load_union(ttls: list[str], root: Path) -> Graph:
    """TTL 들을 하나의 Graph 로 (query.py·metrics.py 와 같은 방식). 빈 목록이면 UNION_GRAPH_PATHS + 온톨로지 glob.

    없는 파일은 ValueError — 호출자가 EXIT_CONFIG 로 다룬다. .ttl 이 아닌 입력(단위 지식 .md 등)은 건너뛴다.
    온톨로지 glob 은 코어와 호출 저장소의 합이다(`resolve_core_glob`).
    """
    files: list[Path] = []
    if ttls:
        for t in ttls:
            f = resolve_path(t, root)
            if f is None:
                raise ValueError(missing_graph_message(t, root))
            files.append(f)
    else:
        for p in UNION_GRAPH_PATHS:
            f = resolve_path(p, root)
            if f is None:
                raise ValueError(missing_graph_message(p, root))
            files.append(f)
        for pat in UNION_GRAPH_GLOBS:
            found = resolve_core_glob(pat, root)
            if not found:
                raise ValueError(f"{pat}: 온톨로지 모듈이 없다")
            files += found
    g = Graph()
    for f in files:
        if f.suffix == ".ttl":
            g.parse(str(f), format="turtle")
    return g


def compact_iri(iri: str) -> str:
    for ns, prefix in COMPACT_PREFIXES:
        if iri.startswith(ns):
            return prefix + iri[len(ns):]
    return iri


def chunk_body(text: str) -> str:
    """단위 지식 파일의 본문 — frontmatter 를 뺀 나머지, 앞뒤 빈 줄 제거. frontmatter 가 없으면 전문이 본문이다.

    판정처는 `body_text` 하나다 (단일 정의 위치 chunk2kg). 경로를 받지 않는 호출자를 위한 이름이고 규칙은 같다 —
    토큰을 세는 자리와 본문을 읽는 자리가 같은 문자열을 봐야 크기 규칙이 뜻을 갖는다.
    """
    return body_text("chunk.md", text)


# ── 문서 뷰 (weave — p12-documents-are-generated: 문서는 저장하지 않고 생성하며 생성 시각과 질의를 적는다) ─────────────────
WEAVE_KINDS = ("adr", "requirements", "changelog", "audit", "questions")
# 작업 집합 예산 게이트 (도입 2단계 구체화 조건 "역할·앵커별 작업 집합 ≤ 예산", handoff/workset-budget-gate-2026-09-22) —
# 앵커가 주어졌을 때만 문서 전체(라벨 목록 + 펼친 본문) 줄 수가 예산을 넘으면 FAIL. 앵커 없는 뷰(적용 범위 전체 라벨
# 목록, 구조적으로 예산을 넘는다)는 판정 밖이라 `//kg:workset` 기본 빌드는 깨지지 않는다
DECISION_PART_FILES = {"conclusion": "conclusion.md", "rationale": "rationale.md", "alternatives": "alternatives.md",  # 결정 기록의 세 부분 (STYLEGUIDE §4)
                       "conventions": "conventions.md"}  # + 선택 넷째 규약 (p4-convention-slot)


# ── 실행 기록과 관측 (r-026 append-only · p0-run-is-an-append-only-memory-chunk · p8-vv-plane-instances memory = 실행 기록) ──
# 관측은 도구가 쓴다 — 생성자는 역할이 아닌 `process:<도구>` 라 writer 검사 밖이다 (validate check_writer). 카탈로그의 executor
# 하위 역할을 도구가 맡는 첫 형태다. V&V 실행 기록은 V&V KB 의 `memory` 지식 종류 디렉토리(kb/vv/run — gen_build VV_PKGS), 가정 판정
# 관측은 개발 KB 의 memory 디렉토리(kb/dev/memory — assume_check)에 놓인다. weave audit 이 두 곳의 최신 관측을 그대로 요약한다
VV_RUN_DIR = KB_VV + "/run"
DEV_MEMORY_DIR = KB_DEV + "/memory"
RUN_GENERATOR = "process:vv_run"                # V&V 실행 기록의 generated.by (tools/vv_run.py --record)
ASSUME_CHECK_GENERATOR = "process:assume_check"  # 가정 판정 관측의 generated.by (tools/assume_check.py GENERATOR · metrics · weave audit 의 단일 정의 위치)
RUN_CASE_TABLE_HEADER = "| 테스트 케이스 | 실행 명령 | 결과 | 소요 |"  # 실행 기록 본문의 테스트 케이스 표 — audit 이 이 헤더로 표를 찾는다
# 기록 표 머리의 전환 (유저 답 Q161-a, Q-0065) — 판정 로그의 `입력 지문` 열이 `입력 해시값` 으로, 실행 기록의 `케이스` 열이
# `테스트 케이스` 로 바뀌었다. 기록은 append-only 라 옛 기록을 고치지 않는다 — 머리를 읽는 곳은 기록 시각(frontmatter 의
# `generated.at`)으로 머리를 가린다: 이 시각 이전 기록은 옛 머리(`*_OLD`)만, 이후 기록은 새 머리만 받는다. 시각을 읽지 못한
# 기록은 새 머리를 요구한다. 전환 시각의 단일 정의 위치가 이 상수다
RECORD_HEADER_SINCE = "2026-10-25T12:26:39+09:00"
RUN_CASE_TABLE_HEADER_OLD = "| 케이스 | 실행 명령 | 결과 | 소요 |"  # 전환 시각 이전 실행 기록의 테스트 케이스 표 머리
# 실행 기록 본문의 검증기 표 — 검증기(`kb/vv/verifier/`)의 실행 명령 행. 테스트 케이스 표와 표를 나눠 행의 종류를 헤더가 정한다.
# run_evidence 는 테스트 케이스 표만 읽는다 — 검증기 행은 테스트 케이스의 결정을 갖지 않는다. 검증기는 테스트 케이스와 같은 합격 기준을 refines 하는
# 자리로만 사슬에 든다 (`case_verifiers`, 유저 답 Q96-a)
RUN_VERIFIER_TABLE_HEADER = "| 검증기 | 실행 명령 | 결과 | 소요 |"
ASSUME_CHECK_TABLE_HEADER = "| 가정 | 판정 유형 | 등급 | 상태 | 직접 영향 | suspect 후보(전이) |"  # 가정 판정 관측의 가정 표 (assume_check.observation)
RUN_VERDICTS = ("pass", "fail", "skip")          # 테스트 케이스 판정 — SKIP 은 PASS 가 아니다 (docs/tools.md 실패 종류 3)


# ── 동시 편집 관측 (결정 p10-co-edit-evidence-from-small-commits, 유저 답 Q96-a) ──
# 동시 편집 쌍은 `bazel run //tools:run_evidence -- --coedit-record` 가 git 에서 뽑아 개발 KB 의 관측 하나로 고정한다. git 은 밀폐 빌드
# 밖이므로 증거 기록(run_evidence)과 링크 후보 뷰(link)는 git 을 읽지 않고 가장 늦은 이 관측만 읽는다 — 같은 리비전에서 같은 후보가 나온다.
COEDIT_MAX_FILES = 20                       # 쌍을 뽑는 커밋의 상한 — 바뀐 단위 지식 파일 수. 이 값의 단일 정의 위치는 여기 하나다
COEDIT_GENERATOR = "process:run_evidence"   # 동시 편집 관측의 generated.by — 역할이 아니라 writer 검사 밖이다
COEDIT_PREFIX = "obs-coedit-"               # 파일명 obs-coedit-<UTC>.md — 같은 디렉토리의 가정 판정 관측과 접두로 갈린다
COEDIT_ITEM_PATH = re.compile(r"^(kb/.+|space/[^/]+|chunks/.+)\.md$")  # 단위 지식 파일 — 단위 지식·설계 공간 (id 가 없는 파일은 쌍에서 뺀다). `chunks/` 는 git 이력의 경로라 남긴다(트리에서는 지시 0192 로 지웠다)
COEDIT_TABLE_HEADER = "| 커밋 | 시각 | 항목 수 | 쌍 수 | 함께 바뀐 항목 |"  # 행마다 항목들의 모든 두 조합이 쌍이다
_COEDIT_UUID = re.compile(r"^chunk/([0-9a-f]{8})-[0-9a-f-]{27}$")
_COEDIT_ITEM = re.compile(r"`([^`]+)`")


def coedit_short(iri: str) -> str:
    """관측에 적는 단위 지식 IRI 의 짧은 꼴 — `id/` 뒤의 국소 이름이고, `chunk/<uuid>` 는 uuid 앞 8자로 줄인다.

    짧은 꼴이 겹치는 항목은 관측을 쓰는 쪽이 국소 이름 전체로 적는다. 읽는 쪽(`coedit_pairs`)은 두 꼴을 다 푼다.
    """
    local = iri[len(str(ID)):] if iri.startswith(str(ID)) else iri
    m = _COEDIT_UUID.match(local)
    return f"chunk/{m.group(1)}" if m else local


def coedit_pairs(paths, known) -> tuple[str | None, set, int]:
    """동시 편집 관측 → (읽은 관측의 경로, 쌍 집합 {frozenset((IRI, IRI))}, 풀지 못한 항목 수).

    `paths` 가운데 파일명이 `COEDIT_PREFIX` 로 시작하는 것의 가장 늦은 것 하나만 읽는다 — 관측은 추가 전용이고 늦은 것이 앞선
    것을 대신한다. `known` 은 지금 트리의 단위 지식 IRI 들이고, 짧은 꼴과 국소 이름 전체를 IRI 로 푸는 데 쓴다.
    관측이 없으면 (None, 빈 집합, 0) 이다.
    """
    obs = sorted((p for p in paths if Path(p).name.startswith(COEDIT_PREFIX) and p.endswith(".md")), key=lambda p: Path(p).name)
    if not obs:
        return None, set(), 0
    table: dict[str, set] = {}
    for iri in known:
        for form in {coedit_short(iri), iri[len(str(ID)):] if iri.startswith(str(ID)) else iri}:
            table.setdefault(form, set()).add(iri)
    pairs, unresolved, inside = set(), 0, False
    for ln in chunk_body(Path(obs[-1]).read_text(encoding="utf-8")).splitlines():
        s = ln.strip()
        if not inside:
            inside = s == COEDIT_TABLE_HEADER
            continue
        if not s.startswith("|"):
            break
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 5 or set(cells[0]) <= {"-"}:
            continue
        items = []
        for form in _COEDIT_ITEM.findall(cells[4]):
            hit = table.get(form, set())
            if len(hit) == 1:
                items.append(next(iter(hit)))
            else:
                unresolved += 1
        items = sorted(set(items))
        pairs.update(frozenset((a, b)) for i, a in enumerate(items) for b in items[i + 1:])
    return obs[-1], pairs, unresolved


def case_verifiers(refines: dict, cases, verifiers) -> dict:
    """테스트 케이스 → 그 테스트 케이스를 돌린 검증기들. 둘이 같은 합격 기준을 `refines` 하면 그 검증기가 테스트 케이스를 돌린 것이다.

    지금의 V&V 구조에서 테스트 케이스와 검증기는 둘 다 합격 기준을 정제한다 — 테스트 케이스가 검증기를 직접 가리키지 않는다. 실행 증거의 사슬
    (run_evidence)과 테스트 공동 커버(`co_cover`)가 이 한 정의를 쓴다. `refines` 는 IRI → 정제 대상 IRI 목록이다.
    """
    by_criteria: dict = {}
    for w in verifiers:
        for k in refines.get(w, ()):
            by_criteria.setdefault(k, set()).add(w)
    return {c: set().union(*(by_criteria.get(k, set()) for k in refines.get(c, ()))) for c in cases}


def co_cover(refines: dict, verifies: dict, cases, verifiers, codes) -> dict:
    """테스트 공동 커버 → {(검증기 W, 개발 항목 A): {테스트 케이스 C}} — `verifies` W→A 의 근거다 (결정 p10-link-judgement-evidence).

    테스트 케이스 C 가 개발 항목 D 를 `verifies` 하고, 같은 합격 기준의 검증기 W 가 C 를 돌리며, `codes` 의 항목 A 가 D 를 `refines` 하면
    테스트 C 가 W 의 대상과 A 를 함께 덮는다. 같은 V&V 항목이 함께 덮는 개발 항목 두 개의 쌍으로 읽지 않는다.
    """
    refined_by: dict = {}
    for a in codes:
        for d in refines.get(a, ()):
            refined_by.setdefault(d, set()).add(a)
    out: dict = {}
    for c, ws in case_verifiers(refines, cases, verifiers).items():
        for d in verifies.get(c, ()):
            for a in refined_by.get(d, ()):
                for w in ws:
                    out.setdefault((w, a), set()).add(c)
    return out


# ══ 판정자·추적 매트릭스·위험·설계 공간 ════════════════════
# 게이트 밖 판정자의 규약, 지식 종류×지식 종류 허용 칸, 위험 표지와 요소 탈락, 후보의 자리가 이 장이다.

# ── 판정자 (게이트 밖 도구 tools/judge.py — 결정 p8-judge-session-agreement, 노트 8.14절) ────────────────────────
# 판정자는 외부 서비스가 아니라 **세션 판정자**(다른 세션·다른 역할의 에이전트)다(유저 답 2026-09-30,
# 결정 p8-judge-session-agreement가 옛 결정 p8-judge-calibration-binding을 대체한다). 판정은 `bazel run` 전용이고 세션 판정자의 응답은
# `--responses` 로 오프라인 입력된다 — 네트워크 호출이 없으므로 `bazel test` 의 밀폐성은 애초에 걸리지 않지만, 판정
# 자체가 세션마다 달라질 수 있어 여전히 게이트 밖이다. 게이트는 **판정 로그의 형식과 필수 필드만** 본다(게이트 id
# judge-log, chunk_lint). 로그의 자리는 V&V KB 의 `memory` 지식 종류 실체, 곧 실행 기록 디렉토리다(vv_run 과 같은 곳,
# 파일명 접두로 갈린다) — 판정은 노트 8.20절 다섯 V&V 하위 역할 중 judge 의 실행이고 kb/dev/memory 는 개발 KB 쪽
# 관측의 자리다. 결과 주석은 `annotation` 지식 종류 실체(kb/vv/verdict)에 주석 형식(p7-commentary-form)으로 나간다.
JUDGE_GENERATOR = "process:judge"         # 판정 로그·결과 주석의 generated.by — 역할이 아니라 writer 검사 밖이다
JUDGE_LOG_DIR = VV_RUN_DIR                # 판정 로그의 자리 = 실행 기록 디렉토리 (append-only, r-026)
JUDGE_LOG_PREFIX = "judge-"               # 파일명 judge-<UTC>.md — vv_run 의 run-<UTC>.md 와 한 디렉토리에서 갈린다
JUDGE_VERDICT_DIR = KB_VV + "/verdict"    # 결과 주석의 자리 = 판정 주석 (`annotation` 지식 종류 실체)
# 판정 로그 본문의 판정 표 — 열이 곧 필수 필드다. 열 하나를 지우면 헤더가 달라져 게이트가 거부한다.
# `일치` 는 필수 여섯 밖의 읽기 열이다 — 같은 (질문·입력 해시값)을 둘 이상의 세션 판정자가 답했을 때만 뜻을 갖고,
# 단독 응답이면 `해당 없음`이다(2026-09-30, 판정자 둘의 일치가 새 임계의 재료 — 결정 p8-judge-session-agreement)
JUDGE_LOG_TABLE_HEADER = "| 질문 id | 대상 | 값 | 확신도 | 판정자 식별자 | 입력 해시값 | 시각 | 처리 | 일치 |"
JUDGE_LOG_TABLE_HEADER_OLD = "| 질문 id | 대상 | 값 | 확신도 | 판정자 식별자 | 입력 지문 | 시각 | 처리 | 일치 |"  # RECORD_HEADER_SINCE 이전 로그의 머리
JUDGE_LOG_FIELDS = ("질문 id", "값", "확신도", "판정자 식별자", "입력 해시값", "시각")  # 결정이 필수로 정한 여섯 — 대상·처리·일치는 읽기 위한 열이다
JUDGE_FORMS = ("noul", "choice", "score")  # 질문의 형 셋 — judge-question-shapes 의 sh:in 과 같은 집합
JUDGE_CHOICE_MAX = 255                     # 선택 집합의 상한 (규칙 ③) — 넘으면 점수 → 선택 2단계다
JUDGE_ROUTES = ("자동 적용", "사람 확인 큐", "판정 보류")  # 임계가 가르는 세 처리 (p8-judge-session-agreement ④ — 자동 적용은 정확도·판별력을 잰 뒤에만 켠다)
JUDGE_QUEUE = JUDGE_ROUTES[1]              # 구간별 정확도를 재기 전의 유일한 처리 (규칙 ②) — 세션 판정자의 확신도는 자기 보고라 지금은 전부 이 처리다
JUDGE_AGREEMENT = ("일치", "불일치", "해당 없음")  # `일치` 열의 닫힌 어휘 — 세션 판정자 둘 이상이 같은 (질문·해시값)에 답했을 때만 일치·불일치, 단독이면 해당 없음
# 판정 로그의 임계는 확신도가 아니라 일치율이다 (Q-0056 Q119-a) — 로그를 그래프로 읽어(judge_log_graph) 이 shape 로 검사한다.
# 미끼 검출 결과는 로그 본문의 한 줄이고 이 접두로 시작한다 (agt:decoyResult)
JUDGE_LOG_SHAPES = "kb/ontology/shapes/confidence-threshold-shapes.ttl"
JUDGE_LOG_DECOY = "미끼 검출 결과 — "
# 판정 로그·결과 주석이 `assumes:` 로 참조하는 가정 (kg/base-kg.ttl). 고유 가정을 기본 가정 앞에 둔다(docs/rules.md 가정 절
# "기본 가정 후 좁힘"). 고유 가정은 토크나이저 고정 성립이다 — 로그를 가르는 상한이 토큰이므로 계수기가 기록의 입력이다
# (ODD id:cond-tokenizer-lock, 유저 답 Q250-a). 이 값은 앞으로 쓰는 기록에만 들어가고 이미 있는 append-only 기록은 고치지 않는다.
# 판정 서비스 가정(`asm-judge-service`)은 서비스 도입 자체가 되돌려져 2026-09-30에 뺐다(handoff/judge-without-service-2026-09-30.md)
JUDGE_ASSUMPTIONS = ("asm-tokenizer-lock-holds", "asm-chunk-conventions")
JUDGE_FINGERPRINT = re.compile(r"^[0-9a-f]{64}$")           # 입력 해시값 = 입력 바이트의 sha256
JUDGE_CONFIDENCE = re.compile(r"^(?:0(?:\.\d+)?|1(?:\.0+)?)$")  # 확신도 = 0 이상 1 이하의 십진 표기


def label_fingerprint(item: dict) -> str:
    """세션 판정자에게 실제로 보인 입력(라벨 + 본문)의 해시값 — sha256(제목 ko \\n 제목 en \\n\\n 본문).

    단일 정의 위치(2026-09-30 vnv 결함 보고 ①) — `tools/judge.py`(판정 응답의 대조 키)와 `tools/label_sample.py`
    (`--judge-sheet`의 `labels.md`가 싣는 해시값)가 이 함수 하나를 쓴다. 단위 지식 파일을 다시 읽어 만드는 해시값(바이트
    sha256)과 다르다 — 라벨 대표성 실험의 미끼는 파일 내용과 판정자에게 보인 내용이 다르므로, 대조 키는 항상
    "보인 것"이어야 한다. `item`은 `title_ko`·`title`·`body` 키를 갖는 딕셔너리다(label_sample.py의 표본 항목,
    judge.py의 --decoys key.json 항목과 같은 모양)."""
    return hashlib.sha256(f"{item.get('title_ko', '')}\n{item.get('title', '')}\n\n{item.get('body', '')}"
                          .encode("utf-8")).hexdigest()


JUDGE_PROFILE_DIR = "kb/ontology/profile/development"      # 질문·척도·임계 온톨로지 모듈 디렉토리 — 단일 정의 위치
JUDGE_QUESTION_SHAPES = "kb/ontology/shapes/judge-question-shapes.ttl"


def judge_load_profile(root: Path, profile: str = JUDGE_PROFILE_DIR, shapes: str = JUDGE_QUESTION_SHAPES) -> Graph:
    """판정 질문·척도·임계 프로파일 온톨로지 모듈과 shape 를 한 그래프로 읽는다.

    단일 정의 위치(2026-09-30 vnv 결함 보고 ⑥) — `tools/judge.py`(질문을 단위 지식에 묻는다)와 `tools/label_sample.py`
    (`--judge-sheet`의 척도 문장을 프로파일에서 그대로 옮긴다)가 이 함수와 `judge_questions`를 같이 쓴다. 둘이
    각자 질의를 복제하면 척도 문장이 갈릴 위험이 생긴다 — 갈리면 판정자가 sheet에서 본 척도와 judge.py 가 파싱하는
    척도가 달라진다."""
    g = Graph()
    # 기본값은 이 모듈의 코어(runfiles)에서, 명시한 다른 자리는 호출 저장소의 뿌리에서 읽는다 (task 0327 손질 5)
    prof = core_path(profile, root) if profile == JUDGE_PROFILE_DIR else root / profile
    shp = core_path(shapes, root) if shapes == JUDGE_QUESTION_SHAPES else root / shapes
    files = sorted(prof.glob("*.ttl")) + ([shp] if shp.is_file() else [])
    if not files:
        raise ValueError(f"{profile}: 프로파일 TTL 이 없다 — 질문·척도·임계의 원본이 거기다")
    for f in files:
        g.parse(f, format="turtle")
    return g


def record_header_old(at) -> bool:
    """기록 시각 `at`(frontmatter `generated.at` 의 값, 없으면 None) → 그 기록이 옛 표 머리(`*_OLD`)를 받는가.

    시간대가 있는 시각이 `RECORD_HEADER_SINCE` 이전일 때만 참이다. 시각이 없거나, 읽지 못하거나, 시간대가 없으면 거짓이고
    그 기록은 새 머리를 요구한다 (Q161-a). 기록 머리를 시각으로 가르는 판단의 단일 정의 위치가 이 함수다 (Q164-a)."""
    if at is None:
        return False
    try:
        when = datetime.fromisoformat(str(at).replace("Z", "+00:00"))
    except ValueError:
        return False
    return when.tzinfo is not None and when < datetime.fromisoformat(RECORD_HEADER_SINCE)


def judge_log_rows(text: str) -> list[dict]:
    """판정 로그 파일의 글 → 판정 표의 행들 [{열 이름: 칸}]. 칸의 역따옴표는 벗긴다. 표가 없으면 빈 목록이다.

    `judge_log_graph`(shape 검사)와 `run_evidence`(판정 증거)가 이 한 읽기를 쓴다. 쌍 판정 행의 `대상` 칸은 `parse_pair_target` 이 푼다.
    표 머리는 기록 시각(frontmatter `generated.at`)으로 가린다 — `RECORD_HEADER_SINCE` 이전 로그는 `JUDGE_LOG_TABLE_HEADER_OLD` 만,
    이후 로그와 시각을 읽지 못한 로그는 `JUDGE_LOG_TABLE_HEADER` 만 받는다. 행의 열 이름은 어느 쪽이든 새 머리의 것이다."""
    cols = [c.strip() for c in JUDGE_LOG_TABLE_HEADER.split("|")[1:-1]]
    m = re.search(r"^generated:\s*\{[^}]*?\bat:\s*([^,}\s]+)", text, re.MULTILINE)
    header = JUDGE_LOG_TABLE_HEADER_OLD if record_header_old(m.group(1) if m else None) else JUDGE_LOG_TABLE_HEADER
    lines = chunk_body(text).split("\n")
    start = next((i for i, l in enumerate(lines) if l.strip() == header), None)
    rows = []
    for line in lines[start + 2:] if start is not None else []:
        if not line.strip().startswith("|"):
            break
        cells = [c.strip().strip("`").strip() for c in line.strip().split("|")[1:-1]]
        if len(cells) == len(cols):
            rows.append(dict(zip(cols, cells)))
    return rows


def judge_log_graph(text: str) -> Graph:
    """판정 로그 파일의 글 → 그래프 (agt:JudgementLog 하나와 표의 행마다 agt:JudgementRow 하나, judge-threshold-ontology).

    판정 표는 `JUDGE_LOG_TABLE_HEADER` 의 열을 읽고(`judge_log_rows`), 미끼 검출 결과는 `JUDGE_LOG_DECOY` 로 시작하는 줄의 나머지다.
    `대상` 칸은 `agt:judgeTarget` 이다 — 쌍 꼴(`parse_pair_target`)이면 앵커와 대상 둘, IRI 하나면 그 하나다. 열이나 줄이
    없으면 그 트리플을 내지 않는다 — 없음의 판정은 shape(`JUDGE_LOG_SHAPES`)가 한다. 저장하지 않는 파생 그래프다.
    """
    from rdflib import BNode, Literal
    from rdflib.namespace import XSD
    m = re.search(r"^id:\s*(\S+)\s*$", text, re.MULTILINE)
    log = URIRef(m.group(1)) if m else BNode()
    g = Graph()
    g.add((log, RDF.type, AGT.JudgementLog))
    for cell in judge_log_rows(text):
        row = BNode()
        g.add((log, AGT.hasJudgementRow, row))
        g.add((row, RDF.type, AGT.JudgementRow))
        g.add((row, AGT.judgeId, Literal(cell["판정자 식별자"])))
        g.add((row, AGT.judgeAgreement, Literal(cell["일치"])))
        g.add((row, AGT.judgeRoute, Literal(cell["처리"])))
        pair = parse_pair_target(cell["대상"])
        for t in (pair[:2] if pair else ([cell["대상"]] if cell["대상"].startswith(str(ID)) else [])):
            g.add((row, AGT.judgeTarget, URIRef(t)))
        if JUDGE_CONFIDENCE.match(cell["확신도"]):
            g.add((row, AGT.judgeConfidence, Literal(cell["확신도"], datatype=XSD.decimal)))
    for line in chunk_body(text).split("\n"):
        if line.startswith(JUDGE_LOG_DECOY):
            g.add((log, AGT.decoyResult, Literal(line[len(JUDGE_LOG_DECOY):].strip())))
    return g


def judge_log_violations(text: str, shapes_path) -> list:
    """판정 로그의 글을 `JUDGE_LOG_SHAPES` 로 검사한 위반 메시지 목록 — 빈 목록이면 통과다 (Q-0056 Q119-a)."""
    from pyshacl import validate as shacl_validate
    from rdflib.namespace import SH
    shapes = Graph()
    shapes.parse(str(shapes_path), format="turtle")
    conforms, report, _ = shacl_validate(judge_log_graph(text), shacl_graph=shapes)
    if conforms:
        return []
    return sorted({str(msg) for msg in report.objects(None, SH.resultMessage)})


def judge_questions(g: Graph) -> dict:
    """등록된 판정 질문 — {지역명: {iri, label, label_en, text, form, scale, options}}. `judge_load_profile`과 짝이다."""
    out = {}
    for q in g.subjects(RDF.type, AGT.JudgeQuestion):
        if not isinstance(q, URIRef):
            continue
        form = str(next(g.objects(q, AGT.questionForm), ""))
        out[str(q).rsplit("/", 1)[-1]] = {
            "iri": str(q), "form": form,
            "label": label_of(g, q) or str(q),
            "label_en": label_of(g, q, "en") or str(q).rsplit("/", 1)[-1],
            "text": str(next(g.objects(q, SKOS.definition), "")),
            "scale": sorted(str(s) for s in g.objects(q, AGT.scaleSituation)),
            "options": sorted(str(o) for o in g.objects(q, AGT.choiceOption)),
        }
    return out


# ── 추적 매트릭스 (TIM — 지식 종류×지식 종류의 허용 칸; 노트 14.1 정정본 3단계 "매트릭스", metrics 3단계 대리 · weave audit 이 같은 정의) ──
# (링크 종류, 출발 지식 종류, 도착 지식 종류). 앞 7칸은 개발 KB 안의 정제·대체·만족 링크, 뒤 6칸은 V&V 사슬(p8-scenario-ladder-rungs ·
# p8-pass-criteria): 목표 derivesFrom 요구 · 기준 refines 목표 · 테스트 케이스 refines 기준 · 검증기 refines 테스트 케이스, 같은 높이의 verifies —
# concrete 테스트 케이스 → 결정, executable 검증기 → 산출물. logical 높이는 기준이 목표를 refines 하는 것으로 검증 대응이 성립하므로
# contract→decision `verifies` 칸이 없다 (유저 답 Q30-b, 2026-10-04)
TIM_CELLS = (("refines", "decision", "requirement"), ("serves", "decision", "requirement"), ("supersedes", "decision", "decision"),
             ("satisfies", "contract", "decision"), ("derivesFrom", "schema", "decision"), ("constrains", "schema", "contract"),
             ("satisfies", "artifact", "decision"),
             # 검증 목표 ↔ 요구의 칸은 `derivesFrom` 하나다 — functional 높이의 검증 대응은 목표가 요구를 derivesFrom 하는
             # 것으로 성립하므로 `verifies`:requirement→requirement 칸은 두지 않는다 (유저 답 Q30-b · Q52-a)
             ("derivesFrom", "requirement", "requirement"), ("refines", "contract", "requirement"), ("refines", "schema", "contract"),
             ("refines", "artifact", "schema"), ("verifies", "schema", "decision"),
             ("verifies", "artifact", "artifact"), ("refines", "artifact", "decision"), ("refines", "artifact", "contract"))
# `refines`:artifact→contract 는 V&V 의 정제 계층이다 — verify 질의 `verifies-without-criteria` 가 "검증기는 합격 기준을
# refines 해야 한다"를 이미 강제하므로 그 칸이 표에 없던 것은 누락이었다. 중첩 복합체 보정을 고치자(link_cells) 드러났다.
# `refines`:artifact→decision 은 코드의 정제 계층이다 (p7-code-links-on-file-composite, 유저 승인 2026-09-30) — 파일 복합체가 결정을 `refines` 하고
# 그 결정이 요구에 닿는다. `serves` 가 아닌 까닭은 그 술어의 정의역이 agt:DecisionChunk 이기 때문이다(fulfilment-ontology):
# artifact 단위 지식이 요구를 직접 serves 하면 추론이 그것을 결정으로 만들고 shape DecisionSubstanceShape 이 거부한다.
# 링크의 구축·복원 구분 (유저 결정 2026-09-12 (b), p10-restored-link-marking) — 기준은 술어가 아니라 **증거 종류**다.
# 구축 = 증거가 구축 기록(constructionRecord)뿐인 확정 agt:Link. 본문 식별자 추출(extract_refs)은 직접 트리플(LINK_EXTRACTED)과
# 후보 링크 개체(agt:CandidateLink — cites 만, 증거는 구축 기록)로 나가며 구축·복원 어느 쪽에도 세지 않고 후보로 따로 센다.
# 복원 = 구축 기록이 아닌 증거(proposal — 후보의 출처)를 하나라도 가진 확정 agt:Link. frontmatter `restored:` 표시의 링크에 chunk2kg 가
# 확정 기록(constructionRecord — 사람이 frontmatter 에 적은 편집 시점 기록)과 proposal 을 함께 낸다: 9.11절 규칙 "구축(+) 또는
# 실행(+) 없이 확정 불가"를 verify 질의 confirmed-without-evidence 가 강제하므로 proposal 만으로는 확정 링크가 성립하지 않는다.
# `link` 후보 파이프라인(tools/link.py, //kg:link_candidates)이 후보를 내고 사람이 restored: 로 확정한다
LINK_EXTRACTED = (AGT.cites, AGT.usesConcept)
CONSTRUCTION_EVIDENCE = AGT.constructionRecord
# 링크 상태 (link-state-ontology agt:linkState) — 후보·확정의 값. 본문 추출 참조(extract_refs 의 agt:cites)는 후보 링크 개체
# (agt:CandidateLink, "candidate")로 나가고 frontmatter 링크는 확정(agt:ConfirmedLink, "confirmed")이다 (p10-extracted-references-are-
# candidates, 유저 승인 2026-09-19). 상태는 증거 종류가 아니라 "누가 링크 키에 적었는가"로 갈린다 — 둘 다 증거는 구축 기록이다.
# chunk2kg·extract_refs 는 rdflib 없이 돌므로 같은 문자열을 getattr 폴백으로 갖는다
LINK_STATE_CANDIDATE = "candidate"
LINK_STATE_CONFIRMED = "confirmed"
# 단위 지식 uuid 는 work-id 다 (p10-split-keeps-work-identity, 유저 승인 2026-09-19). 분할 조각은 frontmatter `specializationOf: <원 IRI>`
# 로 원본을 가리키고 chunk2kg 가 prov:specializationOf 를 방출한다. 링크 IRI 는 양 끝의 뿌리 uuid(사슬을 따라 올라간 work-id)로
# 계산한다. 대상은 살아 있는 같은 지식 종류의 단위 지식이어야 하고 사슬은 순환하지 않는다 — validate check_specialization 이 FAIL [specialization],
# 대상 부재는 check_dangling 이 FAIL [dangling] 으로 거부한다. 순환은 chunk2kg 도 (뿌리를 계산할 수 없으므로) 같은 게이트 id 로 거부한다

# ── V&V 정제 계층 사슬 (게이트 `rung-before-descent` — 요구 r-023-rung-before-descent, 유저 결정 Q51-a · Q52-a) ──────────
# 같은 정제 수준의 V&V 검증 대응물(p8-scenario-ladder-rungs 가 정제 수준마다 정한 대응물)이 있어야 다음 정제 수준으로 정제한다. 판정 술어는
# R1 정제 계층 사슬이다 — 정제 수준마다 개발 정제 하나와 그 정제가 닿는 요구의 V&V 대응물을 짝짓는다.
#   functional→abstract  개발 정제(결정 결론 concrete → 요구 functional `refines`·`serves`)의 대상 요구를 derivesFrom 하는 목표가 있다
#   logical→concrete     logical·concrete 부분을 함께 가진 결정 기록이 닿는 요구의 목표 가운데 합격 기준이 `refines` 하는 것이 있다
#   concrete→executable  executable 이 concrete 를 `refines` 하면 그 복합체가 닿는 요구의 목표 → 기준 가운데 검증기가 바인딩한 것이
#                        있다. 바인딩은 검증기 → 기준 `refines` 이거나 검증기 → 테스트 케이스 → 기준 `refines` 다. 사람 확인 기준만 가진
#                        요구는 면제다(Q26-a) — 사람 확인의 판정은 전방 추적 지표와 같은 `HUMAN_CHECK_SLOT` 이다
# 소비자는 게이트(validate check_rung_before_descent)와 지표(metrics vv_facts · forward_trace)다. 대응물의 집합을 한 곳에서 계산한다
HUMAN_CHECK_SLOT = "확인 절차"  # 사람 확인 합격 기준의 가운데 슬롯 (acceptance-criteria-body-shapes — 기계 판정이면 판정 술어)
RUNG_DESCENTS = ("functional→abstract", "logical→concrete", "concrete→executable")


def human_check_criteria(g: Graph, plane: dict) -> set:
    """가운데 슬롯이 `HUMAN_CHECK_SLOT` 인 합격 기준(contract 단위 지식)의 집합 — 사람 확인 기준이다."""
    return {c for c, v in g.subject_objects(AGT.bodySlot) if plane.get(c) == "contract" and str(v) == HUMAN_CHECK_SLOT}


def vv_counterparts(g: Graph, plane: dict, live: set) -> dict:
    """V&V 정제 계층의 대응물 — 개발 요구·검증 목표·목표가 덮는 요구·기준이 달린 목표·기준과 그 바인딩.

    KB 는 단위 지식 위치로 가른다(`kb_of`). 키: `dev_reqs`·`goals`·`covered_reqs`(목표가 derivesFrom 하는 개발 요구)·
    `goals_with_criteria`·`goals_of`(요구 → 목표들)·`criteria_of`(목표 → 기준들)·`bound`(검증기가 바인딩한 기준)·`human`.
    """
    loc = {c: str(next(g.objects(c, AGT.assertionLocation), "")) for c in live}
    vv = {c for c in live if kb_of(loc[c]) == KB_VV}
    dev_reqs = {c for c in live - vv if plane.get(c) == "requirement"}
    goals = {c for c in vv if plane.get(c) == "requirement"}
    goals_of, criteria_of = {}, {}
    for s, o in g.subject_objects(AGT.derivesFrom):
        if s in goals and o in dev_reqs:
            goals_of.setdefault(o, set()).add(s)
    for s, o in g.subject_objects(AGT.refines):
        if o in goals and plane.get(s) == "contract":
            criteria_of.setdefault(o, set()).add(s)
    verifiers = {c for c in vv if plane.get(c) == "artifact"}
    cases = {c for c in vv if plane.get(c) == "schema"}
    case_criteria = {}
    for s, o in g.subject_objects(AGT.refines):
        if s in cases and plane.get(o) == "contract":
            case_criteria.setdefault(s, set()).add(o)
    bound = set()
    for s, o in g.subject_objects(AGT.refines):
        if s in verifiers:
            bound |= {o} if plane.get(o) == "contract" else case_criteria.get(o, set())
    return {"dev_reqs": dev_reqs, "goals": goals, "covered_reqs": set(goals_of), "goals_with_criteria": set(criteria_of),
            "goals_of": goals_of, "criteria_of": criteria_of, "bound": bound, "human": human_check_criteria(g, plane)}


def rung_violations(g: Graph, plane: dict, level: dict, live: set) -> list[tuple]:
    """정제 계층 사슬의 위반 — `(정제 수준, 정제의 주어, 정제의 대상, 요구)` 의 목록. 정제 수준은 `RUNG_DESCENTS` 의 값이다.

    결정 기록은 한 단위다(p7-decision-spans-three-levels) — 복합체가 닿는 요구는 그 부분들에서 `refines`·`serves` 를 따라
    올라가 처음 만나는 개발 요구이고, 올라간 끝이 결정이나 복합체면 그 복합체의 부분들에서 다시 오른다.
    """
    vc = vv_counterparts(g, plane, live)
    dev = {c for c in live if kb_of(str(next(g.objects(c, AGT.assertionLocation), ""))) == KB_DEV}
    comp_of, parts = {}, {}
    for comp, part in g.subject_objects(AGT.hasDirectPart):
        comp_of[part] = comp
        parts.setdefault(comp, set()).add(part)
    up = {}
    for pred in (AGT.refines, AGT.serves):
        for s, o in g.subject_objects(pred):
            up.setdefault(s, set()).add(o)

    def unit(x):
        if x in parts:
            return parts[x] | {x}
        if plane.get(x) == "decision" and x in comp_of:
            return parts[comp_of[x]] | {comp_of[x]}
        return {x}

    def reached(x):
        seen, stack, out = set(), list(unit(x)), set()
        while stack:
            y = stack.pop()
            if y in seen:
                continue
            seen.add(y)
            if y in vc["dev_reqs"]:
                out.add(y)
                continue
            for z in up.get(y, ()):
                stack.extend(unit(z))
        return out

    def concrete(x):
        return any(p in dev and level.get(p) == "concrete" for p in ({x} | parts.get(x, set())))

    out = []
    for pred in (AGT.refines, AGT.serves):
        for s, o in g.subject_objects(pred):
            if (s in dev and plane.get(s) == "decision" and level.get(s) == "concrete"
                    and o in vc["dev_reqs"] and level.get(o) == "functional" and o not in vc["covered_reqs"]):
                out.append((RUNG_DESCENTS[0], s, o, o))
    for d in parts:
        dparts = {p for p in parts[d] if p in live and plane.get(p) == "decision"}
        if {"logical", "concrete"} <= {level.get(p) for p in dparts}:
            head = min((p for p in dparts if level.get(p) == "concrete"), key=str)  # 보고의 자리 — 복합체는 위치가 없다
            for r in reached(d):
                if not vc["goals_of"].get(r, set()) & vc["goals_with_criteria"]:
                    out.append((RUNG_DESCENTS[1], head, r, r))
    for y, x in g.subject_objects(AGT.refines):
        if y not in dev or level.get(y) != "executable" or not concrete(x):
            continue
        for r in reached(x):
            crit = set().union(*(vc["criteria_of"].get(t, set()) for t in vc["goals_of"].get(r, set())))
            machine = crit - vc["human"]
            if (machine or not crit) and not machine & vc["bound"]:
                out.append((RUNG_DESCENTS[2], y, x, r))
    return sorted(set(out), key=lambda v: tuple(map(str, v)))

# ── 위험에서 파생된 항목의 표지 (`exposes`) — 위험 분석 G5 (노트 8.21절, 8.22절 "요인" 단위 지식) ─────────────────
# 항목이 어느 결함 요인(현상)을 노출하려고 서 있는지를 frontmatter `exposes: [<agt: 현상 IRI>…]` 로 적고
# chunk2kg 가 agt:exposesFactor 를 방출한다. **링크 키가 아니다**: 대상이 지식이 아니라 온톨로지 개체라
# 링크 개체(agt:Link)의 치역 밖이고 Bazel deps 도 되지 않는다 — agt:targets 와 같은 자리다.
# 대상이 agt:DefectFactor 의 하위 개체인지는 shape exposes-factor-shapes.ttl 이 판정한다(없는 개체도 거기서 FAIL).
EXPOSES_KEY = "exposes"
EXPOSES_PREDICATE = "agt:exposesFactor"
# 분류 태그 (`tags`) — 결정 p0-classification-by-tags · p3-out-of-odd-case-tagging. 항목에 붙는 태그 값을 frontmatter
# `tags: [<agt: 태그 값 IRI>…]` 로 적고 chunk2kg 가 agt:taggedWith 를 방출한다. **링크 키가 아니다** — 대상이 온톨로지 개체라
# exposes 와 같은 자리다. 값이 범주에 등록된 개념인지와 시나리오마다 ODD 관계 값이 하나인지는 shape tag-shapes.ttl 이 판정한다.
TAGS_KEY = "tags"
TAGS_PREDICATE = "agt:taggedWith"
# ODD 관계 범주의 값 셋 — 원본은 odd-relation-tag-ontology.ttl 의 개체 셋이고 여기는 그래프 없이 frontmatter 만 읽는 case_gen 이 쓰는
# 사본이다. 테스트 케이스는 시나리오의 태그 중 이 값만 물려받는다 (p3-out-of-odd-case-tagging). 값을 늘리면 온톨로지와 함께 바꾼다
ODD_RELATION_TAGS = tuple(str(AGT[n]) for n in ("oddInside", "oddBoundary", "oddOutside"))

# ── 추출 대상 목록 리터럴의 이름 — 단일 정의 위치는 `defs/kb.bzl` 의 그 리터럴이다 (M1, RESIDENCY·load_residency 와 같은 해법) ────
# 여기 손으로 목록을 적지 않는다. `load_extracted_sources` 가 이름으로 지정된 리터럴을 읽어 돌려주고 호출자가 필요한 모양으로
# 옮긴다. `BUILD.bazel`(`//tools:tools` 패키지의 `check_extracted_sources`)이 등록부 사이드카의 존재와 목록이 같은 집합인지
# 로드 시점에 강제한다.
EXTRACTED_SOURCES_NAME = "EXTRACTED_SOURCES"  # 추출 대상 소스 모듈 리터럴의 이름
# 질의 디렉토리 리터럴의 이름 — `tools/<이름>/*.rq` 의 질의 파일 하나가 산출물 단위 지식 하나다(2단계 편입, 2026-10-03).
# 단일 정의 위치는 `defs/kb.bzl` 의 그 리터럴이고 `tools/extract.py` 가 `load_extracted_sources` 로 읽어 디렉토리 소스를 허용한다
EXTRACTED_QUERY_DIRS_NAME = "EXTRACTED_QUERY_DIRS"
# Starlark 소스 리터럴의 이름 — `defs/<이름>.bzl` 의 최상위 정의 하나가 산출물 단위 지식 하나다(유저 답 Q32-a, 2026-10-04).
# 단일 정의 위치는 `defs/kb.bzl` 의 그 리터럴이고 `tools/extract.py` 가 `load_extracted_sources` 로 읽어 `.bzl` 소스를 허용한다
EXTRACTED_STARLARK_NAME = "EXTRACTED_STARLARK"
EXTRACT_QUERY_SUFFIX = ".rq"             # 질의 디렉토리에서 추출하는 파일의 접미사 — SPARQL 질의 하나

# ── 서비스 층 (`layer`) — 지식 종류와 직교하는 역할 속성 agt:inLayer (결정 p0-service-is-a-three-layer-wiki, 2026-10-01) ────
# 항목이 서비스의 어느 층(지식·방법론·프로세스)에서 역할을 갖는지를 frontmatter `layer:` 로 적고 chunk2kg 가
# agt:inLayer 를 방출한다. **링크 키가 아니다**: 대상이 지식이 아니라 온톨로지 개체라 링크 개체(agt:Link)의 치역
# 밖이고 Bazel deps 도 되지 않는다 — agt:targets·agt:exposesFactor 와 같은 자리다.
# **명시가 없어도 방출한다** — 기본값은 지식 층이고, 표시 누락이 산발로 세어지지 않아야 하므로 기본값을 그래프에
# 적는다(결정 근거 "기본값을 지식으로 두는 까닭"). 값 어휘 → 개체의 사상은 chunk2kg.LAYERS 가 단일 정의 위치이고
# (EARS_PATTERNS 와 같은 자리 — 그 도구는 rdflib 없이 타깃마다 돈다), 값의 닫힌 집합은 shape layer-shapes.ttl 이 판정한다.
LAYER_KEY = "layer"
LAYER_PREDICATE = "agt:inLayer"
# 옛 이름 `former_title_ko` — 이름이 바뀐 지식의 과거 표기다(결정 p0-skos-label-synonyms: hiddenLabel 은 과거 표기). 단위 지식의
# 최상위 키는 단위 지식의 옛 이름, `composite:` 선언 안의 같은 키는 복합체의 옛 이름이고 chunk2kg 가 둘 다 `skos:hiddenLabel` @ko 로
# 낸다. 채널 검사 `names` 는 이미 보낸 메시지가 그때의 이름을 적어도 통과시키려고 읽는다 — 발신 전 검사는 현재 이름만 받는다
FORMER_TITLE_KEY = "former_title_ko"


def load_extracted_sources(path: str | Path, name: str = EXTRACTED_SOURCES_NAME) -> tuple[str, ...]:
    """`defs/kb.bzl` 의 이름 목록 리터럴(`EXTRACTED_SOURCES` · `EXTRACTED_QUERY_DIRS` · `EXTRACTED_STARLARK`)을 읽는다
    (M1 단일 정의 위치, load_residency 와 같은 해법, 2026-10-01). 값은 모듈 이름이고 접미사를 붙이지 않는 이유는
    `BUILD.bazel` 의 값과 같은 모양을 유지해서다 — 호출자가 필요한 모양(`tools/<이름>.py`·`tools/<이름>.chunks.yml`)
    으로 옮긴다. 표를 못 읽으면 ValueError — 판정 불가지 통과가 아니다(판정 불가지 통과는 조용히 비는 것과 같다).
    """
    return load_bzl_list(path, name)

# ── 요소 탈락 검사 (`element-drop`) — 현상 P19 의 관측 수단 (위험 분석 G1, vnv 설계 2026-09-29) ────────────────
# "어휘가 없는 소스 요소는 슬롯이 없어 조용히 빠진다"(참조 저장소 R3)를 소스 전수와 방출 전수의 차로 잡는다.
# 차가 공집합이 아니면 FAIL 이다 — 조용히 버려진 요소가 있다는 뜻이고, 대응은 어휘 확장이다(가정 asm-missing-vocabulary-is-signal).
# 검사 둘의 소스 집합은 (a) 단위 지식 frontmatter 의 최상위 키, (b) 프로파일이 선언한 지식 종류 실체 클래스다.
# chunk2kg 가 emit_chunk 에서 직접 읽는 선택 키. 필수 키는 chunk2kg.REQUIRED, 링크 키는 chunk2kg.LINK_KEYS 가 단일 정의 위치이고
# 이 셋의 합집합이 "소비되는 키"다. chunk2kg 가 새 키를 읽으면 여기에 등재한다 — 등재 없이 쓰인 키는 이 게이트가 잡는다.
CHUNK_OPTIONAL_KEYS = ("verified", "sources", "assumes", "pattern", "coUpdatesWith", "part_of", "composite",
                       "restored", "specializationOf", "targets", EXPOSES_KEY, TAGS_KEY, LAYER_KEY, FORMER_TITLE_KEY,
                       *NORM_SECTION_KEYS, *NORM_HEAD_KEYS)  # 절 키 — heading·depth·continues 는 방출, items 는 projectsConvention, numbered·form·columns·link_column·머리 키는 생성기 gen_norms 가 읽는다

# ── 설계 공간 (`-space`) — 열린 설계 변수와 그 후보 (결정 p9-candidate-storage · p9-design-space-file) ───────────
# 후보 링크는 확정 링크와 다른 자리에 산다: 확정은 단위 지식 head(frontmatter 링크 키 → Bazel deps), 후보는 설계 공간(`-space`)이다.
# **후보는 결코 deps 가 되지 않는다** — `-space` 는 kb_chunk 타깃이 아니라 A-Box 그래프(`*-space.ttl`)로만 올라가고
# 그 그래프는 //kg:gate_test 의 --data 다. type 은 지식 종류 이름이 아니라 온톨로지 클래스 `agt:Space` 이고 level 은 logical 이다.
# 후보의 표면 상태 어휘 셋은 링크 상태(agt:linkState)의 기존 값으로 내린다 — 새 상태 어휘를 만들지 않는다 (STYLEGUIDE §0 재사용):
#   open → candidate(agt:CandidateLink) · eliminated → invalid · confirmed → confirmed(agt:ConfirmedLink)
# 배제 근거는 증거 기록의 (−) 한 줄이다 (agt:Evidence · agt:polarity "-") — 근거 없는 배제 금지가 r-011 의 요지다.
SPACE_TYPE = "agt:Space"    # 설계 공간(`-space`)의 frontmatter type
SPACE_LEVEL = "logical"     # 설계 공간(`-space`)의 level — 후보·제약·배제 근거가 사는 수준 (6.4절 수준 허용표)
SPACE_STATUS = ("open", "resolved")                            # agt:spaceStatus 의 값 어휘
SPACE_STATES = ("open", "eliminated", "confirmed")             # 후보의 표면 상태 어휘 (본문 `state:`)
LINK_STATE_INVALID = "invalid"                                 # 배제된 후보의 링크 상태 (link-state-ontology)
# 표면 상태 → (rdf:type 목록, agt:linkState). CandidateLink·ConfirmedLink 는 linkState 의 클래스 표현이므로
# 짝이 어긋나면 verify 질의 link-state-class-mismatch 가 잡는다 — 배제는 클래스 없이 상태만 invalid 다
SPACE_STATE_LINK = {
    "open": ("agt:Link , agt:CandidateLink", LINK_STATE_CANDIDATE),
    "eliminated": ("agt:Link", LINK_STATE_INVALID),
    "confirmed": ("agt:Link , agt:ConfirmedLink", LINK_STATE_CONFIRMED),
}
# 확정 근거가 될 수 있는 증거 종류 (9.11절 "구축(+) 또는 실행(+) 없이 확정 불가", 결정 p9-evidence-ledger-with-belief 의 확정 규칙).
# 유저 결정은 질문지의 답이므로 확정 근거다 (Q-0055 Q111-a, 2026-10-24). 단일 정의 위치는 이 상수다 — space2kg · validate 가 읽고,
# verify 질의 confirmed-without-evidence 의 FILTER 목록이 이 집합과 같은지를 validate.check_confirming_evidence 가 본다
SPACE_CONFIRMING_EVIDENCE = ("constructionRecord", "runResult", "userDecision")
# 유저 결정 증거의 참조 꼴 (Q-0055 Q111-a) — 질문지와 질문 번호 `Q-NNNN#Qn`, 또는 질문 번호 이전 기록의 `legacy/<파일 이름>.md`
USER_DECISION_KIND = "userDecision"
USER_DECISION_REF = re.compile(r"^Q-\d{4}#Q\d+$|^legacy/[^/\s]+\.md$")
# 변수 종류 → 후보 링크의 방향 (Q-0055 Q112-b). 변수 종류는 (링크 타입, 변수 출발 항목의 지식 종류)이다 — 같은 refines 라도 결정
# 변수(출발이 요구 또는 abstract 결정, 후보가 그것을 정제하는 결정)와 코드 변수(출발이 파일 복합체, 그것이 정제하는 계약이
# 후보)는 방향이 반대다. 값 "candidate" 는 후보가 출발점이고 변수의 출발 항목이 끝점이다, "variable" 은 그 반대다. 어느 쪽이든 확정되면
# 출발점 단위 지식의 frontmatter 에 그 링크 키가 적히므로 head 의 확정 링크와 (출발, 끝, 종류)가 같다. 표에 없는 변수 종류는
# space2kg 가 거부한다(조용히 한쪽으로 읽지 않는다). 방향 규칙은 이 표 하나에만 있다
SPACE_CANDIDATE_DIRECTION = {
    ("refines", "requirement"): "candidate",
    ("refines", "decision"): "candidate",
    ("refines", "artifact"): "variable",
}


def space_link_ends(var_from: str, kind: str, from_plane: str, candidate: str) -> tuple:
    """설계 변수의 후보 하나 → 후보 링크의 (출발, 끝). 방향은 `SPACE_CANDIDATE_DIRECTION` 이 정하고 표 밖이면 KeyError 다."""
    if SPACE_CANDIDATE_DIRECTION[(kind, from_plane)] == "candidate":
        return candidate, var_from
    return var_from, candidate


def space_candidate_of(g: Graph, space, link):
    """후보 링크 개체 → 후보 — 두 끝 가운데 변수의 출발 항목(agt:variableFrom)이 아닌 쪽이다. 없으면 None."""
    var_from = next(g.objects(space, AGT.variableFrom), None)
    frm, to = next(g.objects(link, AGT.linkFrom), None), next(g.objects(link, AGT.linkTo), None)
    return frm if to == var_from and frm != var_from else to


# ══ 링크 상태와 suspect 트리거 ════════════════════
# 링크의 상태는 저장값이 아니라 평가 결과다. 그 평가와 트리거 선언, 연결 지표의 제외 지식 종류, 링크 후보의 쌍 판정(task 0262)이 이 장이다.

# ── 링크 상태의 물질화 — suspect 는 저장값이 아니라 평가 결과다 (노트 9.11절, link-state-ontology agt:linkState) ────
# 그래프에 적히는 linkState 는 candidate·confirmed·invalid 셋뿐이다. suspect 는 두 경로의 평가 결과이고 생성물
# (assume_check 의 보고 · metrics 의 포화율)에서만 물질화된다 — 저장하면 그래프와 판정이 어긋나고 이 저장소의 생성물은
# bazel-out 에만 있다. 두 경로는 (a) `when` 이 거짓인 확정 링크 · (b) 선언된 트리거가 지목한 확정 링크다.
LINK_STATE_SUSPECT = "suspect"
# `when` 판정 술어의 범위는 **ODD 속성 참조의 판정**이다 (CEL 전체가 아니다). 항은 `in(<ODD 속성명 | cond 슬러그 | 조건 IRI>)`
# 하나이고 결합은 CEL 연산자 `!`·`&&`·`||` 와 괄호이며 리터럴 `true`·`false` 를 받는다. 비교·산술·함수 호출·ODD 밖 이름은
# 판정하지 않고 unverified 로 남긴다 — 판정 불가를 참으로 읽으면 무효화가 조용히 멈춘다 (0.4절 restrictive).
WHEN_TRUE, WHEN_FALSE, WHEN_UNVERIFIED = "true", "false", "unverified"
# 생성 문서에 그대로 인용되므로 연산자는 코드 스팬으로 감싼다 — 맨 `!` 는 산문의 감탄으로 읽혀 gendoc 이 거부한다
WHEN_GRAMMAR = "`in(<ODD 속성명 | cond 슬러그 | 조건 IRI>)` · `!` · `&&` · `||` · `( )` · `true` · `false`"
_WHEN_IN = re.compile(r"in\s*\(\s*([A-Za-z0-9_:\-./]+)\s*\)")
_WHEN_OP = re.compile(r"&&|\|\||!|\(|\)")
_WHEN_LIT = re.compile(r"(?:true|false)(?![A-Za-z0-9_])")
_WHEN_OTHER = re.compile(r"[^\s()!&|]+|.")


def _when_tokens(expr: str) -> list:
    """식 → 토큰 목록. ("in", 이름) · ("op", 기호) · ("lit", True|False) · ("?", 원문) 넷이다."""
    out, i, n = [], 0, len(expr)
    while i < n:
        if expr[i].isspace():
            i += 1
            continue
        for pat, tag in ((_WHEN_IN, "in"), (_WHEN_OP, "op"), (_WHEN_LIT, "lit")):
            m = pat.match(expr, i)
            if m:
                out.append((tag, m.group(1) if tag == "in" else m.group(0) == "true" if tag == "lit" else m.group(0)))
                i = m.end()
                break
        else:
            m = _WHEN_OTHER.match(expr, i)
            out.append(("?", m.group(0)))
            i = m.end()
    return out


def odd_states(cond_rows: list) -> dict:
    """odd_check.judge_all 의 행들 → when_eval 이 읽는 상태 맵. 한 조건을 네 이름으로 넣는다 — ODD 속성명 ·
    조건 슬러그 · `id:` 축약 · 조건 IRI 전체. 판정 자체는 odd_check 가 하고 여기서 다시 하지 않는다."""
    states: dict = {}
    for r in cond_rows:
        iri = str(r.get("iri") or "")
        slug = iri.split("/")[-1] if iri else ""
        for key in (r.get("name"), slug, ("id:" + slug) if slug else "", iri):
            if key:
                states[key] = r["state"]
    return states


def when_eval(expr: str, states: dict) -> tuple:
    """`when` 식의 판정 → (true|false|unverified, 남긴 것 목록).

    states 는 odd_states 가 만든 {이름: in|out|unverified} 다. 접는 방식은 3값 논리(Kleene)다 — 판정 불가는 참도
    거짓도 아니므로 `A && false` 는 거짓이고 `A && true` 는 판정 불가다. 남긴 것은 판정하지 못한 항·토큰의 목록이며
    범위 밖 구문(WHEN_GRAMMAR 밖)이 거기 담긴다.
    """
    toks = _when_tokens(expr or "")
    left: list = []
    if not toks:
        return WHEN_UNVERIFIED, ["빈 식"]
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def primary():
        t = peek()
        if t is None:
            left.append("식이 항 없이 끝났다")
            return None
        pos[0] += 1
        if t == ("op", "!"):
            v = primary()
            return None if v is None else (not v)
        if t == ("op", "("):
            v = disjunction()
            if peek() == ("op", ")"):
                pos[0] += 1
            else:
                left.append("괄호가 닫히지 않았다")
            return v
        if t[0] == "lit":
            return t[1]
        if t[0] == "in":
            st = states.get(t[1])
            if st is None:
                left.append(f"in({t[1]}) — ODD 조건이 아니다")
                return None
            if st == "unverified":
                left.append(f"in({t[1]}) — 판정 불가 조건")
                return None
            return st == "in"
        left.append(f"범위 밖 토큰 `{t[1]}`")
        return None

    def conjunction():
        v = primary()
        while peek() == ("op", "&&"):
            pos[0] += 1
            r = primary()
            v = False if (v is False or r is False) else (True if (v is True and r is True) else None)
        return v

    def disjunction():
        v = conjunction()
        while peek() == ("op", "||"):
            pos[0] += 1
            r = conjunction()
            v = True if (v is True or r is True) else (False if (v is False and r is False) else None)
        return v

    val = disjunction()
    if pos[0] < len(toks):
        left.append("남은 토큰 `" + " ".join(str(t[1]) for t in toks[pos[0]:]) + "`")
        val = None
    return (WHEN_TRUE if val is True else WHEN_FALSE if val is False else WHEN_UNVERIFIED), left


# ── suspect 트리거의 선언 — 링크 타입별로 좁다 (handoff link-model-robustness-cde-2026-09-19 반영 2) ──────────────
# 자리: 이 상수가 선언의 원본이다 (STYLEGUIDE §7 — 규약 상수의 단일 정의 위치는 kb_lib).
# 형식: (링크 종류, 전파 규칙, 켜짐, 근거). **선언에 없는 종류는 돌지 않는다** — 기본이 꺼짐이다.
# 근거: 외부 실무(Eclipse Capra 와 추적성 유지 연구, docs/references.md 추적성)가 전파를 전 타입에 켜면 추적 매트릭스가
# suspect 로 포화한다고 보고한다. 그래서 정의문이 이미 전파를 규정한 supersedes 하나로 시작하고 나머지는 포화율
# (metrics 의 한 줄)을 보고 켠다.
TRIGGER_INCOMING_OF_TARGET = "incoming-of-target"  # 이 링크의 도착점을 가리키던 다른 확정 링크가 suspect 가 된다
SUSPECT_TRIGGERS = (
    ("supersedes", TRIGGER_INCOMING_OF_TARGET, True,
     "agt:supersedes 의 정의문이 규정한다 — 대체가 일어나면 옛 항목을 충족하던 링크가 전부 suspect 다 (8.11절)"),
    ("refines", TRIGGER_INCOMING_OF_TARGET, False,
     "포화 위험 — 확정 링크의 다수가 refines 라 켜면 매트릭스가 suspect 로 덮인다. 본문 변경 경로는 revalidate 가 맡는다"),
    ("verifies", TRIGGER_INCOMING_OF_TARGET, False,
     "검증 대응물의 변경은 vnv 의 판정 주석과 실행 기록이 맡는다 (8.20절) — 링크 전파로 겹치지 않는다"),
)


def suspect_triggers_on() -> tuple:
    """켜진 트리거만 — (링크 종류, 전파 규칙, 근거)."""
    return tuple((k, rule, basis) for k, rule, on, basis in SUSPECT_TRIGGERS if on)


def _confirmed_links(g: Graph) -> list:
    """확정 링크 개체 → [(링크, 종류, 출발, 도착)]. 후보·배제는 전파의 대상이 아니다."""
    out = []
    for link in sorted(g.subjects(RDF.type, AGT.Link), key=str):
        if str(next(g.objects(link, AGT.linkState), "")) != LINK_STATE_CONFIRMED:
            continue
        kind = str(next(g.objects(link, AGT.linkKind), "")).split("/")[-1]
        f, t = next(g.objects(link, AGT.linkFrom), None), next(g.objects(link, AGT.linkTo), None)
        if f is not None and t is not None:
            out.append((link, kind, f, t))
    return out


def suspect_by_trigger(g: Graph) -> dict:
    """켜진 트리거가 suspect 로 유도하는 확정 링크 → 사유. 저장하지 않는다 (LINK_STATE_SUSPECT 주석)."""
    links = _confirmed_links(g)
    incoming: dict = {}
    for link, kind, f, t in links:
        incoming.setdefault(t, []).append((link, kind, f))
    out: dict = {}
    for kind, rule, _basis in suspect_triggers_on():
        if rule != TRIGGER_INCOMING_OF_TARGET:
            continue
        for link, k, f, t in links:
            if k != kind:
                continue
            for other, ok, of in incoming.get(t, ()):
                if other == link or ok == kind:  # 자기 자신과 같은 종류의 링크(시간축의 사슬)는 뺀다
                    continue
                out.setdefault(other, f"`{kind}` 전파 — {compact_iri(str(t))} 가 대체되었다 (트리거 {rule})")
    return out


def when_verdicts(g: Graph, states: dict) -> list:
    """`agt:when` 을 가진 링크마다 (링크, 종류, 저장 상태, 판정, 유도 상태, 사유).

    유도 상태는 link-state-ontology 의 규칙 그대로다 — `when` 이 거짓이면 후보는 invalid(eliminated), 확정은
    suspect 다. 참이면 저장 상태 그대로이고 판정 불가면 유도하지 않는다 (9.11절, 10.6절).
    """
    rows = []
    for link in sorted(g.subjects(RDF.type, AGT.Link), key=str):
        expr = next(g.objects(link, AGT.when), None)
        if expr is None:
            continue
        kind = str(next(g.objects(link, AGT.linkKind), "")).split("/")[-1]
        state = str(next(g.objects(link, AGT.linkState), ""))
        verdict, left = when_eval(str(expr), states)
        if verdict == WHEN_FALSE:
            derived = LINK_STATE_INVALID if state == LINK_STATE_CANDIDATE else LINK_STATE_SUSPECT
            reason = f"`when` 거짓 — `{expr}`"
        elif verdict == WHEN_TRUE:
            derived, reason = state, f"`when` 참 — `{expr}`"
        else:
            derived, reason = "", f"`when` 판정 불가 — `{expr}`: " + " · ".join(left or ["사유 없음"])
        rows.append((link, kind, state, verdict, derived, reason))
    return rows


def suspect_by_when(g: Graph, states: dict) -> tuple:
    """`when` 이 확정 링크를 suspect 로 유도한 것 → 사유, 그리고 판정 불가 → 남긴 것. 참인 링크는 어느 쪽에도 없다."""
    false_links: dict = {}
    unverified: dict = {}
    for link, _kind, _state, verdict, derived, reason in when_verdicts(g, states):
        if derived == LINK_STATE_SUSPECT:
            false_links[link] = reason
        elif verdict == WHEN_UNVERIFIED:
            unverified[link] = reason
    return false_links, unverified


def suspect_saturation(g: Graph, extra: dict | None = None) -> dict:
    """suspect 포화율 — 확정 링크 가운데 suspect 로 유도된 것의 비율. extra 는 `when` 경로의 결과다.

    포화율을 보지 않으면 트리거를 좁힌 것이 맞는지 알 수 없다 (handoff 반영 2). 반환 키:
    confirmed · by_trigger · by_when · suspect · ratio · with_when.
    """
    trig = suspect_by_trigger(g)
    when_side = dict(extra or {})
    union = set(trig) | set(when_side)
    confirmed = len(_confirmed_links(g))
    return {"confirmed": confirmed, "by_trigger": len(trig), "by_when": len(when_side), "suspect": len(union),
            "ratio": (len(union) / confirmed) if confirmed else None,
            "with_when": sum(1 for l, _k, _f, _t in _confirmed_links(g) if (l, AGT.when, None) in g)}


def draft_end_links(g: Graph, link_keys) -> list[tuple[str, URIRef, str, URIRef]]:
    """`draft` 를 끝으로 둔 확정 링크 — (출발 status, 출발, 링크 키, 끝). 결정 p4-chunk-state-machine 의 "draft 청크는 링크의 끝이 될 수 없다".

    링크는 frontmatter 링크 키(`link_keys` — 호출자가 단일 정의 위치 chunk2kg.LINK_KEYS 를 준다)가 낸 직접 트리플이고, 출발과 끝이 둘 다
    단위 지식(`agt:tokenCount` 를 가진 노드)이며 끝의 status 가 draft 인 것이다. 끝이 복합체이면 status 가 없어 세지 않는다. 출발이
    deprecated 인 링크도 낸다 — 거르는 일은 호출자가 한다. 소비자는 감사 보고의 지표(weave `_audit_draft_ends`)와 게이트
    `draft-end`(validate `check_draft_end`)이고 같은 정의를 쓴다 (유저 답 Q108-a 3단계).
    """
    chunks = set(g.subjects(AGT.tokenCount, None))
    status = {c: str(next(g.objects(c, AGT.status), "")) for c in chunks}
    return sorted(((status[s], s, key, o) for key in link_keys for s, o in g.subject_objects(AGT[key])
                   if s in chunks and o in chunks and status[o] == "draft"), key=lambda r: (str(r[1]), r[2], str(r[3])))


def link_origins(g: Graph) -> dict:
    """링크 개체(agt:Link)의 후보·구축·복원 구분 — metrics 3단계 대리와 weave audit 링크 근거 절이 이 하나의 정의를 쓴다.

    후보 링크 = linkState 가 candidate 인 agt:Link (본문 추출 참조 — extract_refs). 종류별 수를 candidate_kinds 로 낸다.
    확정 링크(나머지) 중 복원 링크 = 구축 기록이 아닌 증거 종류를 하나라도 가진 것 (restored: 표시 → proposal 이 확정 기록과 함께 붙는다),
    구축 링크 = 그 밖(구축 기록 증거뿐 또는 증거 없음). 복원 비율 = 복원 / (확정 구축 + 복원), 분모 0 이면 None —
    후보는 분모에 들어가지 않는다 (p10-extracted-references-are-candidates). extracted 는 본문 식별자 추출의 직접 트리플 수(참고).
    반환 키: links · confirmed · candidates · candidate_kinds{축약 술어: 수} · built · restored · restored_links · no_evidence ·
             extracted{축약 술어: 수} · ratio
    """
    links = sorted(g.subjects(RDF.type, AGT.Link), key=str)
    candidates = [l for l in links if any(str(s) == LINK_STATE_CANDIDATE for s in g.objects(l, AGT.linkState))]
    confirmed = [l for l in links if l not in set(candidates)]
    restored, no_ev = [], 0
    for link in confirmed:
        kinds = [k for e in g.objects(link, AGT.hasEvidence) for k in g.objects(e, AGT.evidenceKind)]
        if not kinds:
            no_ev += 1
        elif any(k != CONSTRUCTION_EVIDENCE for k in kinds):
            restored.append(link)
    candidate_kinds: dict = {}
    for l in candidates:
        k = compact_iri(str(next(g.objects(l, AGT.linkKind), "")))
        candidate_kinds[k] = candidate_kinds.get(k, 0) + 1
    extracted = {compact_iri(str(p)): sum(1 for _ in g.subject_objects(p)) for p in LINK_EXTRACTED}
    built = len(confirmed) - len(restored)
    total = built + len(restored)
    return {"links": len(links), "confirmed": len(confirmed), "candidates": len(candidates), "candidate_kinds": candidate_kinds,
            "built": built, "restored": len(restored), "restored_links": restored, "no_evidence": no_ev,
            "extracted": extracted, "ratio": (len(restored) / total) if total else None}


# ── 연결 지표 제외 지식 종류 (유저 승인 2026-09-23 · 2026-09-29 — handoff/verdict-in-metrics-2026-09-27) ──────────────
# 연결 성분과 CQ20 후방 추적 귀속은 **저작된 지식**만 잰다. `memory`(관측)는 실행의 부산물이고, `annotation`(판정
# 주석)은 산출물에 대한 리뷰이지 요구를 향해 정제되는 항목이 아니다 — 둘 다 저작된 지식의 고립·귀속을 재는 지표의
# 대상이 아니다. `metrics.py` 하나가 이 상수로 성분 계산을, 아래 `ASCRIPTION_EXCLUDED_PLANES` 로 `reaches_req` 분모를 채운다.
LINKAGE_EXCLUDED_PLANES = ("memory", "annotation")
# CQ20 후방 추적의 분모에서 더 빼는 지식 종류 (유저 답 Q116-a, 2026-10-24). 규범 절(`norm`)은 결정의 규약 줄을 문서로 싣는
# 투영이라 요구를 향해 정제되지 않는다. 열린 공간의 후보 결정도 분모에서 빠지며, 그 판정은 결정 완결률과 같은 함수
# (`metrics.decision_units`)가 한다. 연결 성분은 이 상수를 쓰지 않는다. 규범 절도 저작된 지식이라 고립을 재야 하기 때문이다.
ASCRIPTION_EXCLUDED_PLANES = LINKAGE_EXCLUDED_PLANES + ("norm",)

# 연결로 세는 술어 — 단일 정의 위치 (STYLEGUIDE §7, 유저 지시 2026-10-01). 같은 절에 둔다: 제외 지식 종류와 함께 읽히는 선언이다.
# 추적 링크의 잎(docs/rules.md §4 링크 족 표)과 시간축 `supersedes` 다. 링크 밀도·지식 종류×지식 종류 매트릭스(TIM)가
# 보는 집합이고 `metrics.LINKS` 가 이 이름을 쓴다.
TRACE_LINKS = tuple(AGT[p] for p in ("refines", "serves", "satisfies", "verifies", "cites", "targets", "assumes", "supersedes",
                                     "derivesFrom", "constrains", "usesConcept", "allocates", "generates", "coUpdatesWith",
                                     "conflictsWith", "overlapsWith"))
# 연결 성분이 보는 술어 — 추적 링크 잎 + 구성 관계 + `prov:specializationOf` 다. 분할 조각은 원 단위 지식의 정체성을
# 나눠 가진 것이지 새 지식이 아니므로(p10-split-keeps-work-identity) `specializationOf` 하나만 가진 조각은 고립이
# 아니다. 그 술어는 PROV-O 이고 링크의 세 족과 구성 관계 밖이라(p10-link-families, `supersedes` 와 같은 자리) 링크
# 밀도·TIM 에는 들지 않는다 — 연결과 귀속에만 든다.
LINKAGE_PREDICATES = TRACE_LINKS + (AGT.hasDirectPart, PROV.specializationOf)
# 연결 성분이 설계 공간 그래프(`//space:design_space`)에서 보는 술어 — 공간 → 변수 출발 항목(`agt:variableFrom`)과
# 공간 → 후보 링크 개체 → 후보(`agt:hasCandidate` ∘ 변수 출발 항목이 아닌 쪽 끝, `space_candidate_of`)다 (유저 결정 Q60-a). 후보 결론은 head 에 `refines` 를
# 갖지 않으므로(p9-candidate-storage "후보는 절대 deps가 되지 않는다") 이 길이 없으면 후보 결정 기록이 고립 성분이 된다.
# 연결에만 든다 — 후보는 확정 링크가 아니므로 링크 밀도·TIM·확정 링크 수·전방 추적에는 들지 않는다.
SPACE_LINKAGE_PREDICATES = (AGT.variableFrom, AGT.hasCandidate, AGT.linkTo)


def space_linkage_edges(g: Graph) -> list:
    """설계 공간 그래프의 연결 쌍 — (공간, 변수 출발 항목)과 후보마다 (공간, 후보 대상)이다 (유저 결정 Q60-a).

    후보의 state(open·eliminated·confirmed)를 가리지 않는다 — 배제된 후보도 공간이 담은 지식이다.
    """
    var_from, has_cand, _ = SPACE_LINKAGE_PREDICATES
    edges = []
    for space, frm in g.subject_objects(var_from):
        edges.append((space, frm))
        for link in g.objects(space, has_cand):  # 후보는 변수 출발 항목이 아닌 쪽 끝이다 (방향은 SPACE_CANDIDATE_DIRECTION)
            cand = space_candidate_of(g, space, link)
            if cand is not None:
                edges.append((space, cand))
    return sorted(edges, key=lambda e: (str(e[0]), str(e[1])))


def open_space_candidates(g: Graph) -> set:
    """열린 공간(`agt:spaceStatus "open"`)의 열린 후보(state open → linkState candidate)가 가리키는 대상 IRI 집합이다.

    결정 완결률이 이 집합에 결론이 든 결정을 따로 센다 (유저 결정 Q60-a). resolved 공간의 confirmed 후보는 확정 결정이므로
    들지 않는다.
    """
    _, has_cand, _ = SPACE_LINKAGE_PREDICATES
    open_state = SPACE_STATE_LINK["open"][1]
    out = set()
    for space, st in g.subject_objects(AGT.spaceStatus):
        if str(st) != SPACE_STATUS[0]:
            continue
        for link in g.objects(space, has_cand):
            cand = space_candidate_of(g, space, link)
            if cand is not None and str(next(g.objects(link, AGT.linkState), "")) == open_state:
                out.add(cand)
    return out


def linkage_predicates(g: Graph) -> tuple:
    """연결 성분이 보는 술어 — `LINKAGE_PREDICATES` 에 세 족(`agt:dependsOn` 아래)의 잎을 T-Box 에서 더한 집합이다.

    족은 `rdfs:subPropertyOf` 로 정의되므로(p10-link-families) 고정 목록만 보면 새 잎이 성분에서 빠진다 — 측정
    2026-10-04: 절 항목의 `agt:projectsConvention`(⊑ `agt:references`)이 빠져 성분 26. 그래서 하위 속성을 전이적으로
    따라간다. T-Box 가 입력에 없으면(`agt:dependsOn` 의 하위가 없으면) 조용히 고정 목록으로 줄지 않고 죽는다.
    """
    seen, stack = set(), [AGT.dependsOn]
    while stack:
        for s in g.subjects(RDFS.subPropertyOf, stack.pop()):
            if s not in seen:
                seen.add(s); stack.append(s)
    if not seen:
        raise SystemExit("linkage_predicates: agt:dependsOn 의 하위 속성이 그래프에 없다 — 온톨로지 모듈을 입력으로 준다")
    return LINKAGE_PREDICATES + tuple(sorted(seen - set(LINKAGE_PREDICATES), key=str))
# CQ20 후방 추적 귀속이 거슬러 오르는 술어 — 조각은 원 단위 지식을 거쳐 요구에 닿는다. 복합체 형제 경유는 따로다.
# `satisfies` 는 logical 칸을 채운 계약이 결정을 가리키는 술어라 그 결정을 거쳐 요구에 닿는다
# (p6-contract-logical-is-content, 유저 결정 Q241-a). 이 상수의 쓰임은 CQ20 후방 추적(`metrics.back_trace`) 하나다
ASCRIPTION_PREDICATES = (AGT.refines, AGT.serves, AGT.satisfies, PROV.specializationOf)
# 군집 탐지(`community`)의 엣지 종류 — 세 족의 잎만 본다. 시간축 `supersedes` 는 빼고, 정체성 관계
# `specializationOf` 도 빼므로 군집은 조각과 원본을 한 단위로 제안하지 않는다 (군집은 연결·귀속 지표가 아니다).
COMMUNITY_EDGE_KINDS = tuple(AGT[p] for p in ("refines", "serves", "cites", "usesConcept", "coUpdatesWith",
                                              "conflictsWith", "overlapsWith"))


def plane_of_node(g: Graph, c) -> str:
    """단위 지식 노드의 지식 종류 — rdf:type 가운데 지식 종류 클래스인 것(plane_of_class). 실체 클래스는 건너뛴다. 없으면 빈 문자열이다."""
    for t in g.objects(c, RDF.type):
        plane = plane_of_class(t)
        if plane:
            return plane
    return ""


def chunk_planes(g: Graph) -> dict:
    """단위 지식 → 지식 종류 이름 — rdf:type 중 지식 종류 클래스인 첫 것 (plane_of_class, 단일 정의 위치 chunk2kg.CLASS_PLANE)."""
    out = {}
    for c in g.subjects(AGT.tokenCount, None):
        plane = plane_of_node(g, c)
        if plane:
            out[c] = plane
    return out


def item_plane_resolver(g: Graph):
    """항목 → 지식 종류의 함수. 단위 지식은 제 지식 종류고, 복합체는 부분(agt:hasDirectPart)을 따라 내려가 첫 단위 지식의 지식 종류다.

    **중첩 복합체는 깊이만큼 따라간다**(p4-composite-as-part-of) — 코드의 추출은 파일 → 절 → 정의 두 단이다
    (p7-code-links-on-file-composite). 순환은 방문 집합으로 막고 판정은 verify 질의 `composite-cycle` 이 한다. 없으면 None 이다.
    """
    plane = chunk_planes(g)
    part_of_comp = {}
    for comp, part in g.subject_objects(AGT.hasDirectPart):
        part_of_comp.setdefault(comp, part)

    def plane_of(node):
        seen = set()
        while node is not None and node not in seen:
            if plane.get(node):
                return plane[node]
            seen.add(node)
            node = part_of_comp.get(node)
        return None
    return plane_of


def link_cells(g: Graph) -> set:
    """링크 개체(agt:Link)가 채운 (종류, 출발 지식 종류, 도착 지식 종류) 칸의 집합.

    복합체 IRI 는 지식 종류가 없으므로 `item_plane_resolver` 로 부분의 지식 종류를 따라 보정한다 — 결정 기록의 부분은 전부
    decision 이다. 1단만 보면 파일 복합체를 가리키는 링크가 칸을 채우지 못한다.
    """
    plane_of = item_plane_resolver(g)
    cells = set()
    for link in g.subjects(RDF.type, AGT.Link):
        f, t = next(g.objects(link, AGT.linkFrom), None), next(g.objects(link, AGT.linkTo), None)
        kind = str(next(g.objects(link, AGT.linkKind), "")).split("/")[-1]
        pf, pt = plane_of(f), plane_of(t)
        if kind and pf and pt:
            cells.add((kind, pf, pt))
    return cells


# ── 쌍 판정의 질문과 대상 꼴 ────────────────────
# 동시 편집이 첫 근거인 링크 후보를 판정자 둘이 쌍 단위로 판정한다. 질문은 종류가 겹침이면 `overlapsHolds`, 그 밖이면
# `proposedLinkHolds` 이고 둘 다 noul 형이다. 판정 로그의 `대상` 열은 `<앵커 IRI> ↔ <대상 IRI> · <링크 종류>` 의 고정 꼴이다 —
# 링크 종류를 함께 적는 까닭은 `proposedLinkHolds` 의 답이 종류마다 다르고 증거를 붙일 후보 링크 개체의 IRI 가 종류를 담기 때문이다.
JUDGE_PAIR_QUESTIONS = {"overlapsWith": "overlapsHolds"}   # 링크 종류 → 질문. 표에 없는 종류는 JUDGE_PAIR_DEFAULT 다
JUDGE_PAIR_DEFAULT = "proposedLinkHolds"
JUDGE_PAIR_SEP, JUDGE_PAIR_KIND_SEP = " ↔ ", " · "
JUDGE_PAIR_TARGET = re.compile(r"^(\S+) ↔ (\S+) · ([A-Za-z]+)$")
JUDGE_NOUL_POLARITY = {"yes": "+", "no": "-"}              # noul 값 → 증거 극성. 그 밖의 값은 증거가 아니다
POLARITY_MARK = {"+": "+", "-": "−"}                  # 증거 극성 → 생성 뷰의 표기. 반박은 U+2212 다 — 단독 하이픈은 G14 의 빈 칸 표기와 겹친다 (agt:polarity 정의 "지지(+) 또는 반박(−)")


def pair_question(kind: str) -> str:
    """링크 종류 → 그 후보를 묻는 판정 질문의 지역명."""
    return JUDGE_PAIR_QUESTIONS.get(kind, JUDGE_PAIR_DEFAULT)


def pair_target(anchor: str, target: str, kind: str) -> str:
    """판정 로그 `대상` 열의 쌍 꼴 — `parse_pair_target` 이 되읽는다."""
    return f"{anchor}{JUDGE_PAIR_SEP}{target}{JUDGE_PAIR_KIND_SEP}{kind}"


def parse_pair_target(cell: str) -> tuple[str, str, str] | None:
    """판정 로그 `대상` 열 → (앵커 IRI, 대상 IRI, 링크 종류). 쌍 꼴이 아니면(단일 항목 판정) None 이다."""
    m = JUDGE_PAIR_TARGET.match(cell.strip().strip("`").strip())
    return (m.group(1), m.group(2), m.group(3)) if m else None


# ── 쌍 판정의 해시값과 링크 후보 뷰의 판정 넷 ────────────────────
# 링크 후보 뷰(tools/link.py)의 후보 표 열 — 쌍 판정지(`label_sample.py --pair-sheet`)가 이 열 이름으로 표를 되읽는다
LINK_CANDIDATE_COLUMNS = ("#", "앵커 (ko)", "앵커 파일", "링크 종류", "대상 (ko)", "대상 IRI", "근거 종류",
                          "근거 값 (인용 식별자 / 테스트 케이스 슬러그 / 공유 개념 수 / 승계: 원본 / 판정 극성)", "판정자 값",
                          "판정 (채택 / 기각)")
# 동시 편집이 첫 근거인 후보의 판정 넷 — 판정 증거(agt:judgement)의 극성으로 가른다. 사람 확인 큐에는 일치(+,+) 전부와 일치(−,−)의
# 표본이 오른다 (task 0303, Q165-c)
JUDGED_AGREE_YES, JUDGED_AGREE_NO, JUDGED_DISAGREE, JUDGED_NONE = "일치(+,+)", "일치(−,−)", "불일치", "판정 없음"
# 일치(−,−) 표본 — 쌍마다 sha256(시드 ∣ 앵커 IRI ∣ 대상 IRI ∣ 링크 종류)으로 순위를 매겨 가장 작은 크기만큼 큐에 올린다. 사람이 표본에서
# 성립하는 링크를 찾으면 판정자가 놓친 비율의 재료다. 표본 밖 일치(−,−)는 큐 밖 절에 후보로 남는다 (task 0303, Q165-c)
JUDGED_NO_SAMPLE_SEED = "20261025"
JUDGED_NO_SAMPLE_SIZE = 20
JUDGED_NO_SAMPLE_MARK = "표본(−,−)"


def judged_class(polarities: list) -> str:
    """판정 증거의 극성 목록 → 판정 넷 가운데 하나. 판정자 둘 미만이면 판정 없음이다 — 단독 응답은 일치를 이루지 못한다."""
    if len(polarities) < 2:
        return JUDGED_NONE
    if set(polarities) == {"+"}:
        return JUDGED_AGREE_YES
    if set(polarities) == {"-"}:
        return JUDGED_AGREE_NO
    return JUDGED_DISAGREE


def pair_fingerprint(question: str, kind: str, anchor: dict, target: dict) -> str:
    """쌍 판정의 대조 해시값 — sha256(질문 id ∣ 링크 종류 ∣ 앵커 라벨·본문 ∣ 대상 라벨·본문).

    `label_fingerprint` 와 같은 원칙이다 — 판정자에게 **보인 것**의 해시값이고, 쌍 판정지(`label_sample.py --pair-sheet`)가 싣고
    `judge.py --pairs` 가 응답을 찾는 데 쓴다. 두 항목은 `title_ko`·`title`·`body` 키의 딕셔너리다."""
    def shown(it: dict) -> str:
        return f"{it.get('title_ko', '')}\n{it.get('title', '')}\n\n{it.get('body', '')}"
    return hashlib.sha256("\x1f".join((question, kind, shown(anchor), shown(target))).encode("utf-8")).hexdigest()


def pair_record_fingerprint(anchor_bytes: bytes, target_bytes: bytes) -> str:
    """쌍 판정 로그의 `입력 해시값` — sha256(앵커 파일 바이트 ∥ 대상 파일 바이트). 두 파일 중 하나라도 바뀌면 판정이 낡는다."""
    return hashlib.sha256(anchor_bytes + target_bytes).hexdigest()


# ══ 생성 skill 과 마크다운 구조 ════════════════════
# 도구 docstring 에서 skill 을 내는 표와 마크다운 펜스·제목·링크의 공용 헬퍼가 이 장이다.

# ── 생성 skill (gen_skills — agrtls K "skill 은 손으로 쓰지 않고 지식·절차에서 생성한다", 로드맵 6단계) ──────────────────
# 어떤 도구를 skill 로 내는가와 그 절차의 원본 절은 이 표가 단일 정의 위치다. 본문(무엇·언제·사용법)은 도구 모듈의 docstring 이
# 원본이고, 생성기(tools/gen_skills.py)가 둘을 합쳐 .claude/skills/<도구-kebab>/SKILL.md 를 트리에 쓴다. 생성물은 BUILD 와
# 같은 이유로 커밋 대상이며(도구 없이도 skill 이 읽혀야 한다) //:skills_drift_test 가 재생성과 비교한다.
#   tool      tools/<tool>.py 이며 tools/BUILD.bazel 에 같은 이름의 py_binary 가 있어야 한다
#   section   원본 절 — docs/ 아래 문서 `<파일>#<GitHub 앵커>`. 생성기가 앵커 실재를 검사한다
#   when      언제 쓰는가 한 문장(단정 서술형) — skill frontmatter 의 description
#   commands  대표 명령 1~3
SKILLS_DIR = ".claude/skills"
# docs/tools.md 의 "## 게이트 총람 — …" 제목 앵커 — 단일 정의 위치(M1, 2026-10-02). gen_skills.py 의 안내문과 아래
# SKILLS 표의 gendoc·doccheck 절이 이 상수를 참조한다 — 제목을 고치면 이 한 곳만 고친다.
GATE_CATALOGUE_ANCHOR = "게이트-총람--원본은-gates-리터럴이고-이-표는-그-투영이다"
_SKILLS_READING = (  # 조회·갱신 — 작업 집합·질의·영향·가정·재검증·ODD·도장·용어 제안·정합성·미결·후보·지표
    {"tool": "workset", "section": "method.md#8-조회",
     "when": "dispatch 전에 역할·수준 창·앵커로 거른 작업 집합(라벨 목록과 이웃 본문)을 컨텍스트 예산 안에서 뽑을 때 쓴다.",
     "commands": ["bazel build //kg:workset --//kb:role=developer --//kb:anchor='<라벨|IRI>' --//kb:levels=concrete",
                  "cat bazel-bin/kg/workset-developer.md"]},
    {"tool": "query", "section": "method.md#8-조회",
     "when": "역량 질문(CQ)의 답을 그래프에서 라벨 목록으로 얻거나 한 항목이 무엇을 가리키는지 SPARQL 로 확인할 때 쓴다.",
     "commands": ["bazel run //tools:query", "bazel run //tools:query -- CQ-07 --labels",
                  "bazel run //tools:query -- CQ-19 --labels --bind '?x=<IRI|id:슬러그|라벨>'"]},
    {"tool": "impact", "section": "method.md#12-영향-분석",
     "when": "단위 지식·결정을 고치기 전에 영향 항목 수·지식 종류 분포·suspect 가 될 링크 수·승인이 필요한 결정 수를 계산할 때 쓴다.",
     "commands": ["bazel run //tools:impact -- //kb/dev/requirement:<타깃>", "bazel run //tools:impact -- //kb/dev/decision:<결정> --universe //kb/..."]},
    {"tool": "assume_check", "section": "method.md#7-갱신",
     "when": "가정을 ODD 조건으로 판정해 깨진 가정의 직접 영향 집합과 suspect 후보를 내거나 --break 로 인위 파괴 실험을 할 때 쓴다.",
     "commands": ["bazel run //tools:assume_check", "bazel run //tools:assume_check -- --break cond-build-system",
                  "bazel run //tools:assume_check -- --record && python3 tools/gen_build.py --root ."]},
    {"tool": "revalidate", "section": "method.md#7-갱신",
     "when": "단위 지식 본문을 고친 뒤 base 리비전 대비 재검증 대상(링크 상대·복합체 형제·하류 의존자)을 표로 낼 때 쓴다.",
     "commands": ["bazel run //tools:revalidate -- --base HEAD", "bazel run //tools:revalidate -- --base <rev> --out /tmp/revalidate.md"]},
    {"tool": "odd_check", "section": "method.md#2-odd-작성",
     "when": "세션 시작이나 환경 변경 뒤에 실제 조건이 ODD 안인지 CHECKS 명령으로 판정해 이탈을 보고할 때 쓴다.",
     "commands": ["bazel run //tools:odd_check", "bazel run //tools:odd_check -- --out /tmp/odd-check.md"]},
    {"tool": "endorse", "section": "method.md#13-저작-흐름과-완료",
     "when": "쓰기 권한 역할이 검토를 마친 단위 지식에 verified 를 붙여 writer 검사를 해소할 때 쓴다.",
     "commands": ["bazel run //tools:endorse -- --by orchestrator/<모델> --at <ISO 8601> <단위 지식 파일…>"]},
    {"tool": "term_propose", "section": "method.md#10-일반화",
     "when": "관측에서 뽑은 개념 후보를 검사를 거쳐 온톨로지 승인 큐(kb/ontology/proposals/)에 제안할 때 쓴다.",
     "commands": ["bazel run //tools:term_propose -- --id <slug> --kind class --parent agt:<상위> --label-ko '<한글>' --label-en '<english>' --definition '<속+종차>' --cq CQ-NN --derived-from <관측 IRI> --derived-from <관측 IRI>"]},
    {"tool": "consistency", "section": "method.md#9-뷰",
     "when": "커밋 전에 중복·라벨 형식·용어 옛 표기·단정성(추측·구어·대시 밀도)·첨가(메타 문장·채움·빈 값 이상 표기)·목록 규칙 후보를 보고로 확인할 때 쓴다.",
     "commands": ["bazel build //kb:consistency && cat bazel-bin/kb/consistency.md"]},
    {"tool": "open_questions", "section": "method.md#9-뷰",
     "when": "무엇이 아직 미결인지 — 설계 공간(`space/*-space.md`)의 status·후보와 단위 지식의 선택 슬롯 `미확정:` 에 든 질문을 문서에 적지 않고 집계에서 인용할 때 쓴다.",
     "commands": ["bazel build //kg:open && cat bazel-bin/kg/open.md"]},
    {"tool": "choices", "section": "method.md#5-후보-관리",
     "when": "무엇을 아직 고르지 않았는가 — 열린 설계 변수와 그 후보를 체크박스(`[ ]` 열림 · `[-]` 배제 + 근거 · `[x]` 확정)로 확인할 때 쓴다.",
     "commands": ["bazel build //space:choices && cat bazel-bin/space/choices.md"]},
    {"tool": "metrics", "section": "method.md#완료-판정",
     "when": "고아율·CQ19·CQ20 커버리지·도입 단계 통과 조건 같은 수치를 문서에 적지 않고 생성물에서 인용할 때 쓴다.",
     "commands": ["bazel build //kg:metrics && cat bazel-bin/kg/metrics.md"]},
)


# ── 생성 skill — 저작·검증 도구의 표 (앞 절의 이어지는 블록) ────────────────────
# 표를 둘로 나눈 까닭은 하나였을 때 절 항목이 `artifact` 상한(2,856 토큰)을 넘었기 때문이다
# (결정 p1-chunk-unit-is-tokens 의 분할). 표의 순서가 skill 의 순서이므로 두 블록을 **이어 붙인**
# `SKILLS` 가 여전히 단일 정의 위치다 — 생성물의 바이트는 나누기 전과 같다.
_SKILLS_AUTHORING = (  # 저작·검증 — 추출·BUILD·링크 복원·V&V 실행·판정·문서 뷰·생성 문서·문서 현행성·토큰
    {"tool": "extract", "section": "method.md#3-단위-지식-저작",
     "when": "소스 파일을 고친 뒤 `artifact` 지식 종류의 모듈 항목과 질의 항목을 다시 추출하고 등록부의 개명·신설·삭제를 맞출 때 쓴다.",
     "commands": ["bazel run //tools:extract -- tools/kb_lib.py", "bazel test //:extract_drift_test",
                  "python3 tools/gen_build.py --root . && bazel test //..."]},
    {"tool": "gen_build", "section": "method.md#6-연결",
     "when": "단위 지식을 추가·삭제하거나 frontmatter 링크(refines·serves·supersedes·verifies)를 고친 뒤 BUILD 를 재생성하고 드리프트를 검사할 때 쓴다.",
     "commands": ["python3 tools/gen_build.py --root .", "python3 tools/gen_build.py --check --root .", "bazel test //:build_drift_test"]},
    {"tool": "link", "section": "method.md#6-연결",
     "when": "frontmatter 링크가 없는 단위 지식 쌍의 복원 후보를 체계 안 증거(본문 인용·테스트 공동 커버·개념 공유)로 뽑아 사람이 restored 표시로 확정할 때 쓴다.",
     "commands": ["bazel build //kg:link_candidates && cat bazel-bin/kg/link-candidates.md",
                  "python3 tools/gen_build.py --root . && bazel test //...   # 앵커 단위 지식에 링크 키와 restored: 를 적은 뒤"]},
    {"tool": "vv_run", "section": "method.md#11-검증--vv-kb로",
     "when": "V&V 테스트 케이스·검증기의 허용 목록 명령(읽기 전용 검증기 열 — `assume_check` 포함, `--record`·저장소 안 `--out` 은 SKIP)을 "
             "실행해 그 기대(종료 코드·문구)와 대조하고 pass·fail·skip 을 판정해 실행 기록(kb/vv/run/, append-only)을 남길 때 쓴다.",
     "commands": ["bazel run //tools:vv_run -- --record", "bazel run //tools:vv_run -- --verifier <슬러그>",
                  "python3 tools/gen_build.py --root . && bazel test //..."]},
    {"tool": "judge", "section": "method.md#11-검증--vv-kb로",
     "when": "게이트 밖에서 등록된 판정 질문을 단위 지식에 물어 값과 확신도를 받고 판정 로그·결과 주석을 남길 때 쓴다. "
             "판정자는 외부 서비스가 아니라 세션 판정자다 — 응답은 `--responses`로 오프라인 입력한다.",
     "commands": ["bazel run //tools:judge -- --list",
                  "bazel run //tools:judge -- --question labelRepresentsBody --responses r1.json --record <단위 지식 파일…>",
                  "bazel run //tools:judge -- --question bodyHasOneClaim --responses r1.json --responses r2.json "
                  "--decoys key.json --into /tmp/judge <단위 지식 파일…>"]},
    {"tool": "weave", "section": "method.md#9-뷰",
     "when": "결정 기록·요구 색인·변경 이력·감사 보고서·질문 반영처를 저장하지 않고 그래프와 관측, 질문지에서 생성해 인용할 때 쓴다.",
     "commands": ["bazel build //kg:audit && cat bazel-bin/kg/audit.md", "bazel build //kb/dev:adr //kb/dev:requirements //kb/dev:changelog",
                  "bazel build //kb/dev:questions && cat bazel-bin/kb/dev/questions.md"]},
    {"tool": "gendoc", "section": f"tools.md#{GATE_CATALOGUE_ANCHOR}",
     "when": "생성기를 고친 뒤 생성 문서의 머리 블록·표·목차·링크·비율 표기가 규약 G1~G18 안인지 게이트와 같은 방식으로 검사할 때 쓴다.",
     "commands": ["bazel test //:gendoc_test",
                  "bazel run //tools:gendoc -- bazel-bin/kg/metrics.md bazel-bin/kb/dev/index.md"]},
    {"tool": "doccheck", "section": f"tools.md#{GATE_CATALOGUE_ANCHOR}",
     "when": "문서를 고친 뒤 죽은 링크·앵커·백틱 경로·산문 문체를 게이트와 같은 방식으로 검사할 때 쓴다.",
     "commands": ["bazel run //tools:doccheck -- *.md docs/*.md --target-only docs/agent-knowledge-system-notes.md",
                  "bazel test //:doccheck_test"]},
    {"tool": "tokens", "section": "rules.md#1-chunk--자립적-최소-지식-단위",
     "when": "단위 지식이 상한(저작 산문 1,092 · 인용 2,856)에 얼마나 가까운지 보거나 분할 대상을 고를 때 쓴다 — 지식 종류별 "
             "분포·42의 배수별 초과 수·컨텍스트 예산의 환산·상위 20 단위 지식을 고정된 어휘로 낸다.",
     "commands": ["bazel run //tools:tokens", "bazel run //tools:tokens -- --out /tmp/tokens.md",
                  "bazel run //tools:tokens -- kb/dev/decision/<결정>/conclusion.md"]},
)
SKILLS = _SKILLS_READING + _SKILLS_AUTHORING


def label_of(g: Graph, node, lang: str = "ko") -> str:
    """개체의 rdfs:label — 요청 언어 → 다른 언어 → 축약 IRI 순. 라벨이 인터페이스다 (p4-label-is-the-interface)."""
    labels = list(g.objects(node, RDFS.label))
    for lab in labels:
        if getattr(lab, "language", None) == lang:
            return str(lab)
    return str(labels[0]) if labels else compact_iri(str(node))


# ── 마크다운 구조 헬퍼 — 펜스·제목 앵커·링크 (doccheck 과 생성 문서 게이트의 공용) ────────────────
# 앵커 규칙은 GitHub 과 같다. doccheck·weave·gen_skills·gendoc 이 모두 여기를 쓴다 (STYLEGUIDE §7).
MD_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
MD_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")
MD_CODE_SPAN = re.compile(r"(`+)(.+?)\1")
MD_LINK_TEXT = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
MD_HTML_TAG = re.compile(r"<[^>]+>")
MD_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:")


def frontmatter_end(lines: list[str]) -> int:
    """YAML frontmatter 뒤 첫 줄의 0-기준 색인. frontmatter 가 없으면 0 이다."""
    if lines and lines[0].strip() == "---":
        try:
            return lines[1:].index("---") + 2
        except ValueError:
            return 0
    return 0


def md_lines(lines: list[str]):
    """(줄 번호, 줄) — 코드 펜스·frontmatter·HTML 주석 안은 산문이 아니므로 건너뛴다."""
    fence: str | None = None
    in_comment = False
    start = frontmatter_end(lines)
    for i, line in enumerate(lines[start:], start=start + 1):
        if in_comment:
            if "-->" in line:
                in_comment = False
                line = line.split("-->", 1)[1]
            else:
                continue
        m = MD_FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            continue
        if m:
            fence = m.group(1)
            continue
        if "<!--" in line:
            head, _, tail = line.partition("<!--")
            if "-->" in tail:
                line = head + tail.split("-->", 1)[1]
            else:
                in_comment = True
                line = head
        yield i, line


def slug(text: str) -> str:
    """GitHub 제목 앵커 규칙 — 소문자, 공백→'-', 문자·숫자·결합 부호·'-'·'_' 외 제거."""
    text = MD_LINK_TEXT.sub(r"\1", text)
    text = MD_HTML_TAG.sub("", text)
    out = []
    for c in text.lower():
        if c == " ":
            out.append("-")
        elif c in "-_" or c.isalnum() or unicodedata.category(c).startswith("M"):
            out.append(c)
    return "".join(out)


def heading_anchors(headings: list[str]) -> list[str]:
    """제목들의 GitHub 앵커 — 문서 순서로 같은 slug 는 -1, -2 … 로 구분한다."""
    seen: dict[str, int] = {}
    out = []
    for h in headings:
        s = slug(h)
        n = seen.get(s, 0)
        seen[s] = n + 1
        out.append(s if n == 0 else f"{s}-{n}")
    return out


def md_anchors(lines: list[str]) -> set[str]:
    """파일의 제목 앵커 집합."""
    return set(heading_anchors([m.group(2).strip() for _, line in md_lines(lines) if (m := MD_HEADING.match(line))]))


def find_links(line: str):
    """줄 안의 인라인 링크 목적지 — `](` 뒤에서 괄호 짝을 맞춰 읽는다. 제목("…")은 뗀다."""
    i = 0
    while True:
        j = line.find("](", i)
        if j < 0:
            return
        depth, k = 1, j + 2
        while k < len(line) and depth:
            depth += {"(": 1, ")": -1}.get(line[k], 0)
            k += 1
        if depth:
            return
        dest = line[j + 2:k - 1].strip()
        i = k
        if dest.startswith("<") and ">" in dest:
            dest = dest[1:dest.index(">")]
        else:
            dest = dest.split()[0] if dest.split() else ""
        yield dest

# ══ 생성 문서와 코드의 추출 ════════════════════
# 에이전트가 만드는 마크다운의 규약 G1~G18 과 코드를 단위 지식으로 올리는 추출의 규약이 이 장이다.


# ── 생성 문서 규약 G1~G18 — 에이전트가 만드는 마크다운의 형태 (유저 지시 2026-09-21) ─────────────
# 출력 형태를 생성 전에 고정하고, 파싱·형식 복구를 없애며, 확신 상태(입력 해시값·생성 시각·질의)를 값으로 남긴다.
# 여기가 규약의 단일 정의 위치다 — 상수·머리 블록 방출·검사가 한 곳에 있고 생성기와 게이트가 같은 것을 import 한다 (STYLEGUIDE §7).
# G16(표기 통일성)·G17 오탐률 측정(2026-09-29, 생성 뷰 전부 + SKILL.md 19)으로 G16 은 표기 통일성 부분만 게이트로
# 올렸다(19건 중 1건, 오탐 0) — "목표를 붙여야 하는가"는 여전히 사람 판단이다. G17 은 후보 7건 전부가 오탐이라
# (CQ 정식 문구·주석 인용·이미 값이 있는 문장의 부연) 게이트로 올리지 않고 check_gendoc 의 둘째 반환값(보고 전용)으로만 낸다.
GENDOC_VERSION = "gendoc/1"               # OKF 행위자 표기의 버전 (docs/rules.md 생성자 표기). 도구별이 아니라 규약 하나의 버전이다
GENDOC_TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"  # G3 — ISO 8601 UTC 초 해상도. 오프셋 표기(+00:00)·분 해상도를 쓰지 않는다
GENDOC_TIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
NONE_MARK = EMPTY_REVIEWED                # G14 — 생성 문서의 빈 값 표기. 빈 셀·em dash·"N/A" 를 쓰지 않는다. 단일 정의 위치는 EMPTY_VALUE 셋의 첫 값 하나다
RATIO_DIGITS = 1                          # G15 — 백분율 소수 자릿수
VALUE_DIGITS = 3                          # G15 — 백분율이 아닌 수치(모듈러리티 Q·Jaccard·링크 밀도·소요 초)의 자릿수
GENDOC_TOC_MIN = 120                      # G12 — 본문이 이 줄 수를 넘으면 목차 절을 둔다 (ISO/IEC/IEEE 26514:2022 9.10.5)
GENDOC_TOC_HEADING = "목차"
GENDOC_INPUT_INLINE_MAX = 6               # G4 — 입력 목록을 머리 블록에 그대로 쓰는 상한. 넘으면 입력 파일 절로 접는다
GENDOC_INPUTS_HEADING = "입력 파일"
GENDOC_HEAD_KEYS = ("생성기", "생성 시각", "입력", "질의", "재현")  # 순서 고정 (G2~G6). 그 뒤가 성격 경고 한 줄 (G7)
GENDOC_H1_SUFFIX = "(생성 파일)"
GENDOC_VIEW_MARK = "이 파일은 뷰다."              # G7 — Bazel 뷰
GENDOC_TREE_MARK = "생성 파일 — 손으로 고치지 않는다."  # G7 — 생성 트리 파일 (SKILL·BUILD)
GENDOC_DETERMINISTIC_NOTE = "생성 시각·입력 해시값은 없다 — 재생성 바이트 비교가 그 자리의 건전성 장치다"
# 인용 구역 — 생성물이 단위 지식 본문을 그대로 옮긴 자리. 원본 단위 지식이 자기 게이트(chunk_lint prose·본문 토큰 상한)를 이미 통과했고
# 생성기는 원문을 고쳐 쓰지 않으므로(p12-generated-document-form), 서식 규칙 G10·G11·G14·G15·G16·G18 은 이 구역을
# 판정하지 않는다. 문서 전체에 걸리는 구조 규칙 G8·G9·G12·G13 은 구역 안에도 그대로 적용한다 — 인용이 문서를 깨뜨리면 안 된다.
GENDOC_QUOTE_OPEN = "<!-- 인용 시작: 단위 지식에서 그대로 옮긴 값 — 원본이 자기 게이트를 통과했다 -->"
GENDOC_QUOTE_CLOSE = "<!-- 인용 끝 -->"
GENDOC_QUOTE_LINE = "<!-- 인용 -->"  # 한 줄짜리 인용 — 라벨처럼 그래프에서 그대로 가져온 값을 담은 줄의 끝에 붙인다
GENDOC_QUOTE_EXEMPT = ("G10", "G11", "G14", "G15", "G16", "G18")
_GENDOC_BAZEL_OUT = re.compile(r"^(?:\.\./)*(?:bazel-out/[^/]+/(?:bin|genfiles)/|external/)")
_GENDOC_PCT = re.compile(r"(?<![\d/.])(\d+(?:\.\d+)?)%")
_GENDOC_PCT_OK = re.compile(r"\d+/\d+ = \*{0,2}$")
_GENDOC_EMPTY_CELL = re.compile(r"^(?:|-|—|–|N/A|n/a|없음\s*\(\s*\))$")
# G16 — 목표 표기(STYLEGUIDE §9 권장, 결정 p12-generated-document-form "목표 표기" 행): 목표가 정의된 수치에는
# `(목표 <값>)`을 붙이고 표기를 한 꼴로 맞춘다. "붙여야 하는가"(그 수치에 목표가 정의돼 있는가)는 문서 밖 지식이라
# 사람 판단으로 남긴다 — 여기서 기계 판정하는 것은 이미 쓰인 표기의 통일성뿐이다. 콜론 변형 `(목표: …)`은 그 밖의
# 전부(`(목표 …)`, 공백 하나 뒤 값)와 갈라진 표기다(2026-09-29 오탐률 측정 — 생성 뷰 전부에서 19건 중 1건, 오탐 0).
GENDOC_TARGET_BAD_RE = re.compile(r"\(목표:")
# G17(보고 전용, 게이트 아님) — 시점 의존 표현(STYLEGUIDE §9 권장): "현재·최신·지금"을 값 대신 쓰지 않는다.
# "값 대신 쓰였는가"는 기계로 못 가른다 — 2026-09-29 오탐률 측정에서 인용·제목·표 헤더를 뺀 후보 7건 전부가
# CQ 정식 문구·주석 단위 지식 본문의 인용·이미 값이 적힌 문장의 부연이라 오탐이었다(kg/cq.md·kg/metrics.md·kg/open.md).
# 그래서 게이트로 올리지 않고 후보만 낸다 — 판정은 사람 몫이다.
GENDOC_TIME_WORD_RE = re.compile(r"현재|최신|지금")


def utc_stamp(when: datetime) -> str:
    """주어진 시각의 G3 표기 — ISO 8601 UTC 초 해상도.

    관측 생성기(`assume_check`·`vv_run`)가 자기 `now` 를 frontmatter 와 본문 두 자리에 같은 꼴로 적을 때 쓴다.
    커밋된 관측 기록은 append-only 라 표기가 바뀌어도 소급하지 않는다 (유저 승인 2026-09-23).
    """
    return when.astimezone(timezone.utc).strftime(GENDOC_TIME_FORMAT)


def now_utc() -> str:
    """G3 의 생성 시각 — ISO 8601 UTC 초 해상도."""
    return utc_stamp(datetime.now(timezone.utc))


def pct(n: int, d: int) -> str:
    """G15 — 비율은 `n/d = p.p%` 꼴이다. 분모 없는 백분율을 쓰지 않는다. 0 분모는 없음이다 (G14)."""
    return f"{n}/{d} = {100 * n / d:.{RATIO_DIGITS}f}%" if d else NONE_MARK


def num(x: float) -> str:
    """G15 — 백분율이 아닌 수치의 자릿수. 모듈러리티 Q·Jaccard·링크 밀도·소요 초가 같은 자릿수를 쓴다."""
    return f"{x:.{VALUE_DIGITS}f}"


def gendoc_input_name(path: str) -> str:
    """입력 파일의 표기 — 샌드박스의 bazel-out·external 접두를 떼어 워크스페이스 상대 경로로 보인다."""
    return _GENDOC_BAZEL_OUT.sub("", str(path).replace(os.sep, "/"))


# ── union 구성과 증분 — 머리 `입력` 줄의 트리플 수를 구성원별 몫으로 가른다 (G4, 유저 답 Q40-a) ─────────────

# union 구성의 이름 — 같은 이름의 수치가 도구마다 갈리는 이유를 머리 블록 안에 남긴다 (현상 P21 의 관측 수단, vnv 설계 2026-09-29).
# 구성을 밝히지 않으면 트리플 수가 다른 것이 결함인지 구성 차이인지 문서만 보고 가릴 수 없다 — 참조 저장소 R5 가 그 형태다.
# 순서는 선언 순서이고(경로 정렬이 아니다) 표에 없는 그래프 파일은 stem 으로 뒤에 붙는다 — 구성원을 숨기지 않는다.
# 구성원마다 **증분**을 붙인다 (유저 답 Q40-a, 2026-10-04): 선언 순서대로 앞 구성원들의 합집합에 더한 트리플 수다. 구성원 단독
# 크기가 아니다 — 구성원끼리 트리플이 겹치므로 단독 크기의 합은 총수가 아니다. 증분의 합은 총수와 같고 G4 가 그것을 판정한다.
GENDOC_UNION_MEMBERS = (
    ("kg/chunks-kg.ttl", "chunks"),
    ("kg/base-kg.ttl", "base"),
    ("kg/catalog-kg.ttl", "catalog"),
    ("kg/composite-kg.ttl", "composite"),
    ("kg/references-kg.ttl", "references"),
    ("kb/odd/", "odd"),
    ("kb/ontology/", "ontology"),
    ("space/", "space"),
    ("kg/gates-kg.ttl", "gates"),
)
GENDOC_UNION_UNREAD = "?"  # 읽지 못한 구성원의 증분 자리 — 합이 총수와 갈려 G4 가 FAIL 로 드러낸다
GENDOC_UNION_RE = re.compile(r"트리플 (\d+) \(union: ([^)]*)\)")
GENDOC_UNION_PART_RE = re.compile(r"(\S+) \+(\d+)")
_GENDOC_TRIPLES: dict[str, frozenset] = {}  # 그래프 파일 → 트리플 집합. 한 프로세스에서 같은 파일을 두 번 파싱하지 않는다


def _gendoc_graph_triples(path: str):
    """그래프 파일 하나의 트리플 집합 — 경로 그대로, 없으면 워크스페이스 루트 기준으로 찾는다. 못 읽으면 None.

    빈 노드는 파싱마다 새 노드다. 생성기의 union 적재(`load_union` · `metrics`)도 파일마다 따로 파싱하므로 두 셈이 같다.
    """
    f = Path(path) if Path(path).is_file() else resolve_path(str(path), workspace_root())
    if f is None:
        return None
    key = str(f.resolve())
    if key not in _GENDOC_TRIPLES:
        g = Graph()
        try:
            g.parse(str(f), format="turtle")
        except Exception:  # noqa: BLE001 — 머리 블록은 셈을 못 해도 나간다. 표기는 GENDOC_UNION_UNREAD 이고 G4 가 판정한다
            return None
        _GENDOC_TRIPLES[key] = frozenset(g)
    return _GENDOC_TRIPLES[key]


def gendoc_union(paths) -> str:
    """머리 블록의 규모 자리에 붙는 union 구성 — `union: chunks +a · base +b · …` 꼴. 그래프 파일(`.ttl`)만 센다.

    구성원의 증분은 선언 순서(GENDOC_UNION_MEMBERS, 그 뒤 표에 없는 파일의 stem 순)대로 앞 구성원들의 합집합에 더한
    트리플 수다(유저 답 Q40-a). 호출자가 적재한 그래프의 총수와 증분의 합이 같다 — 게이트 `gendoc` G4 가 판정한다.
    """
    graphs = [p for p in paths if gendoc_input_name(p).endswith(".ttl")]
    groups, matched = [], set()
    for frag, label in GENDOC_UNION_MEMBERS:
        hit = [p for p in graphs if frag in gendoc_input_name(p)]
        if hit:
            groups.append((label, hit))
            matched.update(map(str, hit))
    rest: dict[str, list] = {}
    for p in graphs:
        if str(p) not in matched:
            rest.setdefault(gendoc_input_name(p).rsplit("/", 1)[-1][:-4], []).append(p)
    groups += sorted(rest.items())
    if not groups:
        return "union: " + NONE_MARK
    seen: set = set()
    parts = []
    for label, files in groups:
        before = len(seen)
        unread = False
        for p in files:
            t = _gendoc_graph_triples(p)
            if t is None:
                unread = True
            else:
                seen |= t
        parts.append(f"{label} +{GENDOC_UNION_UNREAD}" if unread else f"{label} +{len(seen) - before}")
    return "union: " + " \u00b7 ".join(parts)


def gendoc_union_errors(value: str) -> list[str]:
    """G4 — 머리 `입력` 줄의 `트리플 <n> (union: …)` 에서 증분의 합이 총수와 같은지. 근거 문장들(없으면 빈 목록).

    union 표기가 없는 줄은 판정하지 않는다 — 표기의 유무는 게이트 밖이다(p12-generated-document-input-section).
    """
    m = GENDOC_UNION_RE.search(value)
    if not m or m.group(2).strip() == NONE_MARK:
        return []
    total, body = int(m.group(1)), m.group(2)
    members = [x.strip() for x in body.split("\u00b7")]
    bad = [x for x in members if not GENDOC_UNION_PART_RE.fullmatch(x)]
    if bad:
        return [f"G4 union 구성원에 증분이 없다 ({' · '.join(bad)}) — `<구성원> +<증분>` 꼴이다. kb_lib.gendoc_union 을 쓴다"]
    s = sum(int(GENDOC_UNION_PART_RE.fullmatch(x).group(2)) for x in members)
    if s != total:
        return [f"G4 union 증분의 합 {s} 가 트리플 총수 {total} 와 다르다 — 구성원 증분은 선언 순서대로 앞 구성원들의 합집합에 더한 수다"]
    return []


def input_fingerprint(paths) -> str:
    """G4 의 입력 해시값 — 정렬된 경로 순으로 내용을 이어 SHA-256, 앞 12자. 리비전보다 정확하고 샌드박스에서도 얻는다."""
    h = hashlib.sha256()
    for p in sorted(paths, key=gendoc_input_name):
        try:
            h.update(Path(p).read_bytes())
        except OSError:
            h.update(b"\0missing\0")
    return "sha256:" + h.hexdigest()[:12]


# ── 인용 구역과 머리 블록 — 원문을 옮기는 자리와 머리 다섯 키 (G2~G7) ────────────

def gendoc_quote(body: str) -> list[str]:
    """단위 지식 본문을 그대로 옮긴 구역 — 서식 규칙의 판정 밖임을 표시한다 (원문을 고쳐 쓰지 않는다)."""
    return [GENDOC_QUOTE_OPEN, "", body, "", GENDOC_QUOTE_CLOSE, ""]


def gendoc_quoted_lines(lines: list[str]) -> set[int]:
    """인용 구역에 속하는 1-기준 줄 번호."""
    out: set[int] = set()
    inside = False
    for i, line in enumerate(lines, start=1):
        s = line.strip()
        if s == GENDOC_QUOTE_OPEN:
            inside = True
        if inside or s.endswith(GENDOC_QUOTE_LINE):
            out.add(i)
        if s == GENDOC_QUOTE_CLOSE:
            inside = False
    return out


def gendoc_view_notice(source: str) -> str:
    """G7 — Bazel 뷰의 성격 경고. source 는 고칠 원본(단위 지식·frontmatter·그래프)이다."""
    return f"{GENDOC_VIEW_MARK} 저장하지 않고 인용한다. 고칠 것은 {source}이다 (`p12-documents-are-generated`)"


def gendoc_tree_notice(source: str, target: str) -> str:
    """G7 — 생성 트리 파일(SKILL·BUILD)의 성격 경고. target 은 드리프트를 잡는 검사 타깃이다."""
    return f"{GENDOC_TREE_MARK} 원본은 {source}이다. 검사: `{target}`. {GENDOC_DETERMINISTIC_NOTE}"


def gendoc_header(name: str, purpose: str, tool: str, query: str, reproduce: str, inputs, scale: str,
                  notice: str, input_kind: str = "입력 파일", stamped: bool = True, extra=(), input_note: str = "") -> list[str]:
    """G1~G7 의 머리 블록 — 모든 생성 마크다운의 첫 블록이고 순서가 고정이다.

    Args:
      name: 문서 이름 (h1 의 앞부분, 보통 생성물 파일의 stem).
      purpose: 한 줄 목적.
      tool: 생성기 경로 (`tools/<도구>.py`).
      query: 무엇을 물어 만들었는가 (G5).
      reproduce: 자기 자신을 다시 만드는 명령 (G6). 백틱은 이 함수가 붙인다.
      inputs: 입력 파일 경로들. 목록과 해시값이 여기서 나온다 (G4).
      scale: 규모 수치 (트리플 수 등).
      notice: 성격 경고 한 줄 (G7) — gendoc_view_notice · gendoc_tree_notice.
      input_kind: 입력 목록의 종류 이름 ("그래프 파일" 등).
      stamped: False 면 생성 시각과 해시값을 넣지 않는다 — 재생성 바이트 비교가 건전성 장치인 생성 트리 파일이 그렇다.
      extra: 머리 블록 뒤에 붙일 추가 불릿들.
      input_note: 입력이 파일이 아닐 때(질의 결과·호스트 상태) 그 자리를 대신하는 한 줄. 주면 목록과 해시값을 내지 않는다.

    Returns:
      머리 블록의 줄 목록. 마지막은 빈 줄이다.
    """
    files = [gendoc_input_name(p) for p in inputs]
    listed = " · ".join(f"`{f}`" for f in sorted(files))
    scale_part = f" · {scale}" if scale else ""
    if input_note:
        body = f"{input_note}{scale_part}"
    elif not files:
        body = f"{input_kind} {NONE_MARK}{scale_part}"
    elif len(files) <= GENDOC_INPUT_INLINE_MAX:
        fp = f" · 해시값 `{input_fingerprint(inputs)}`" if stamped else ""
        body = f"{input_kind} {len(files)}개: {listed}{fp}{scale_part}"
    else:
        fp = f" · 해시값 `{input_fingerprint(inputs)}`" if stamped else ""
        body = (f"{input_kind} {len(files)}개{fp}{scale_part} · 전체 목록은 "
                f"[{GENDOC_INPUTS_HEADING}](#{slug(GENDOC_INPUTS_HEADING)})")
    out = [f"# {name} — {purpose} {GENDOC_H1_SUFFIX}", "",
           f"- 생성기: `{tool}` · {GENDOC_VERSION}"]
    if stamped:
        out.append(f"- 생성 시각: {now_utc()}")
    out += [f"- 입력: {body}",
            f"- 질의: {query}",
            f"- 재현: `{reproduce}`",
            f"- {notice}"]
    return out + list(extra) + [""]


def gendoc_inputs_section(inputs, input_kind: str = "입력 파일", stamped: bool = True) -> list[str]:
    """G4 — 머리 블록에 접은 입력 목록의 전체. 입력이 GENDOC_INPUT_INLINE_MAX 를 넘으면 문서 어딘가에 이 절이 있어야 한다.

    `stamped` 가 거짓이면(생성 트리 파일 — 머리 블록에 해시값이 없다) 해시값 문장을 내지 않는다.

    파일 하나하나를 전부 적되 디렉토리로 묶는다 — 목록이 본문을 덮지 않으면서 어느 파일이 들어갔는지 판별된다.
    """
    files = sorted({gendoc_input_name(p) for p in inputs})
    groups: dict[str, list[str]] = {}
    for f in files:
        d, _, base = f.rpartition("/")
        groups.setdefault(d + "/" if d else "./", []).append(base)
    fp = "해시값은 이 목록의 파일 내용을 경로 순으로 이어 낸 SHA-256 의 앞 12자다. " if stamped else ""
    out = [f"## {GENDOC_INPUTS_HEADING}", "",
           f"{input_kind} {len(files)}개다. {fp}디렉토리로 묶었고 빠진 파일은 없다.", ""]
    body = [f"- `{d}` — " + " · ".join(f"`{b}`" for b in sorted(bs)) for d, bs in sorted(groups.items())]
    return out + (body or [f"- {NONE_MARK}"]) + [""]


# ── 목차·표와 조립 — 생성 문서의 뼈대를 세운다 (판정은 다음 절이다) ────────────

def _gendoc_headings(lines: list[str]) -> list[tuple[int, str]]:
    """펜스 밖 제목들의 (수준, 텍스트) — 문서 순서."""
    return [(len(m.group(1)), m.group(2).strip()) for _, line in md_lines(lines) if (m := MD_HEADING.match(line))]


def gendoc_assemble(head: list[str], body: list[str], inputs, input_kind: str = "입력 파일",
                    toc_note: str = "", toc_levels=(2,), stamped: bool = True) -> str:
    """머리 블록 + (G12 가 요구하면) 목차 + 본문 + (G4 가 요구하면) 입력 파일 절 → 문서 전체.

    목차 앵커는 문서 전체의 제목으로 계산한다 — 같은 slug 의 -1, -2 구분이 실제 문서와 같아야 링크가 산다.
    본문이 이미 목차 절을 가지면 덧붙이지 않는다. `stamped` 는 머리 블록(gendoc_header)과 같은 값을 준다 — 거짓이면 입력 파일
    절이 해시값 문장을 내지 않는다.
    """
    n_files = len({gendoc_input_name(p) for p in inputs})
    tail = gendoc_inputs_section(inputs, input_kind, stamped) if n_files > GENDOC_INPUT_INLINE_MAX else []
    rest = list(body) + tail
    have_toc = any(t == GENDOC_TOC_HEADING for _, t in _gendoc_headings(rest))
    if len(head) + len(rest) <= GENDOC_TOC_MIN or have_toc:
        return "\n".join(head + rest) + "\n"
    hs = [(2, GENDOC_TOC_HEADING)] + _gendoc_headings(rest)
    anchors = heading_anchors([t for _, t in hs])
    toc = [f"## {GENDOC_TOC_HEADING}", ""] + ([toc_note, ""] if toc_note else [])
    toc += [f"- [{t}](#{a})" for (lvl, t), a in list(zip(hs, anchors))[1:] if lvl in toc_levels]
    return "\n".join(head + toc + [""] + rest) + "\n"


def gendoc_toc(headings: list[str], note: str = "") -> list[str]:
    """G12 — 목차 절. 앵커는 slug 로 만든다. headings 는 문서에 나오는 순서의 제목 텍스트다."""
    anchors = heading_anchors(headings)
    out = [f"## {GENDOC_TOC_HEADING}", ""] + ([note, ""] if note else [])
    return out + [f"- [{h}](#{a})" for h, a in zip(headings, anchors)] + [""]


def _gendoc_tables(rows: list[tuple[int, str]]) -> list[list[tuple[int, str]]]:
    """연속한 표 줄들의 묶음 — (줄 번호, 줄). 펜스 밖의 '|' 로 시작하는 줄이 표다."""
    blocks: list[list[tuple[int, str]]] = []
    cur: list[tuple[int, str]] = []
    prev = None
    for ln, line in rows:
        if line.lstrip().startswith("|"):
            if cur and prev is not None and ln != prev + 1:
                blocks.append(cur)
                cur = []
            cur.append((ln, line))
        elif cur:
            blocks.append(cur)
            cur = []
        prev = ln
    if cur:
        blocks.append(cur)
    return blocks


def _gendoc_cells(line: str) -> list[str]:
    """표 한 행의 셀 — 이스케이프된 `\\|` 는 셀 구분이 아니다 (GFM 표의 규칙, 생성기가 셀 안의 `|` 를 그렇게 낸다)."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", s)]


# ── 규약 판정 — 규칙군마다 함수 하나이고 `check_gendoc` 이 그것을 합친다 (gendoc 게이트의 본체) ────────────
# 군을 넷으로 가른 기준은 **무엇을 입력으로 보는가**다 — 머리 블록은 본문 앞 몇 줄, 뼈대는 행 목록,
# 블록은 펜스·목차·링크(문서 밖까지), 산문은 산문 조각이다. 합계는 정렬해 내므로 군의 순서가 결과를 바꾸지 않는다.

def _gendoc_head_errors(body: list[str], first: int, rows: list) -> list[tuple[int, str]]:
    """G1·G2~G7 — 머리 블록의 위반. 첫 줄이 h1 이고 그 뒤 머리 키의 순서·값이 고정이다."""
    errors: list[tuple[int, str]] = []
    # h1 한 줄이 첫 줄이고 그 뒤 머리 키의 순서가 고정이다 — `first` 는 본문 첫 줄의 파일 줄 번호다
    if not body or not re.fullmatch(r"# \S.*" + re.escape(GENDOC_H1_SUFFIX), body[0]):
        errors.append((first, f"G1 첫 줄이 `# <이름> — <목적> {GENDOC_H1_SUFFIX}` 가 아니다 — kb_lib.gendoc_header 로 낸다"))
    else:
        if len(body) < 2 or body[1].strip():
            errors.append((first + 1, "G1 h1 다음 줄은 빈 줄이다 — kb_lib.gendoc_header 로 낸다"))
        head = []
        for i, line in enumerate(body[2:], start=2):
            if not line.startswith("- "):
                break
            head.append((first + i, line))
        keys = [k for k in GENDOC_HEAD_KEYS]
        got = [(ln, line[2:].split(":", 1)[0]) for ln, line in head]
        want = [k for k in keys if k != "생성 시각" or any(g == "생성 시각" for _, g in got)]
        for i, k in enumerate(want):
            if i >= len(got) or got[i][1] != k:
                errors.append((head[i][0] if i < len(head) else first + 2,
                               f"G2~G6 머리 블록 {i + 1}번째 항목은 `- {k}:` 다 — 순서는 {' · '.join(want)} 이고 그 뒤가 성격 경고 한 줄이다"))
                break
        else:
            v = {k: head[i][1][2:].split(": ", 1)[-1] for i, k in enumerate(want)}
            if GENDOC_VERSION.split("/")[0] + "/" not in v["생성기"]:
                errors.append((head[0][0], f"G2 생성기 줄에 규약 버전 표기 `{GENDOC_VERSION}` 가 없다 — kb_lib.GENDOC_VERSION 이 단일 정의 위치다"))
            if "생성 시각" in v and not GENDOC_TIME_RE.fullmatch(v["생성 시각"].strip()):
                errors.append((head[want.index("생성 시각")][0],
                               f"G3 생성 시각이 `{GENDOC_TIME_FORMAT}` 가 아니다 (실제 {v['생성 시각'].strip()!r}) — kb_lib.now_utc 를 쓴다"))
            i_in = head[want.index("입력")][0]
            if "생성 시각" in v and "해시값 `sha256:" not in v["입력"]:
                errors.append((i_in, "G4 입력 줄에 해시값(`sha256:<앞 12자>`)이 없다 — kb_lib.input_fingerprint 를 쓴다"))
            errors += [(i_in, e) for e in gendoc_union_errors(v["입력"])]
            if "개:" not in v["입력"] and f"#{slug(GENDOC_INPUTS_HEADING)}" not in v["입력"] and NONE_MARK not in v["입력"]:
                errors.append((i_in, f"G4 입력 줄에 파일 목록이 없다 — 개수만 적지 않는다. 많으면 `{GENDOC_INPUTS_HEADING}` 절로 접는다"))
            if f"#{slug(GENDOC_INPUTS_HEADING)}" in v["입력"] and not any(
                    (m := MD_HEADING.match(line)) and m.group(2).strip() == GENDOC_INPUTS_HEADING for _, line in rows):
                errors.append((i_in, f"G4 입력 줄이 `{GENDOC_INPUTS_HEADING}` 절을 가리키는데 그 절이 없다 — kb_lib.gendoc_inputs_section 을 붙인다"))
            if "`" not in v["재현"]:
                errors.append((head[want.index("재현")][0], "G6 재현 줄의 명령은 백틱 안에 적는다 — 자기 자신을 다시 만드는 명령이다"))
            notice = head[len(want)][1] if len(head) > len(want) else ""
            if GENDOC_VIEW_MARK not in notice and GENDOC_TREE_MARK not in notice:
                errors.append((head[len(want) - 1][0] + 1,
                               "G7 머리 블록 끝에 성격 경고 한 줄이 없다 — kb_lib.gendoc_view_notice · gendoc_tree_notice"))
    return errors


def _gendoc_outline_errors(rows: list, quoted: set) -> list[tuple[int, str]]:
    """G8·G9·G10·G14 — 제목 계층과 표의 형태. 둘 다 문서의 뼈대이고 행 목록만으로 판정된다."""
    errors: list[tuple[int, str]] = []
    # G8 · G9 — 제목 계층은 한 단계씩, h1 은 문서당 하나 (MD001 · MD025 · MD041)
    prev_level = 0
    for ln, line in rows:
        m = MD_HEADING.match(line)
        if not m:
            continue
        level = len(m.group(1))
        if level == 1 and prev_level:
            errors.append((ln, f"G9 문서당 h1 은 하나다 (MD025) — `{m.group(2).strip()[:40]}`"))
        elif prev_level and level > prev_level + 1:
            errors.append((ln, f"G8 제목 계층은 한 단계씩 내려간다 (MD001) — h{prev_level} 다음에 h{level} 이 왔다"))
        prev_level = level

    # G10 — 표는 헤더 행을 갖고 열 수가 같고 앞뒤에 빈 줄이 있다 (MD055 · MD056 · MD058)
    by_ln = dict(rows)
    for block in _gendoc_tables(rows):
        ln0, first_line = block[0]
        if ln0 in quoted:
            continue
        if len(block) < 2 or not re.fullmatch(r"\|[\s:|-]+\|", block[1][1].strip()):
            errors.append((ln0, "G10 표에 헤더 행과 구분 행(`|---|`)이 없다 (MD055)"))
            continue
        width = len(_gendoc_cells(first_line))
        for ln, line in block[1:]:
            if len(_gendoc_cells(line)) != width:
                errors.append((ln, f"G10 표의 열 수가 헤더와 다르다 (MD056) — 헤더 {width}, 이 행 {len(_gendoc_cells(line))}"))
        before, after = by_ln.get(ln0 - 1), by_ln.get(block[-1][0] + 1)
        if before is not None and before.strip():
            errors.append((ln0, "G10 표 앞에 빈 줄이 있어야 한다 (MD058)"))
        if after is not None and after.strip():
            errors.append((block[-1][0] + 1, "G10 표 뒤에 빈 줄이 있어야 한다 (MD058)"))
        # G14 — 빈 셀은 없음으로 적는다
        for ln, line in block[2:]:
            for c in _gendoc_cells(line):
                if _GENDOC_EMPTY_CELL.fullmatch(c):
                    errors.append((ln, f"G14 빈 표 셀 — 비우거나 대시를 쓰지 않고 `{NONE_MARK}` 으로 적는다 (Microsoft Writing Style Guide, Tables)"))
                    break
    return errors


def _gendoc_block_errors(path, lines: list[str], start: int, body: list[str], first: int,
                         rows: list, quoted: set, exists) -> list[tuple[int, str]]:
    """G11·G12·G13 — 펜스의 언어·목차 절의 존재·링크 대상의 실재. 문서 밖을 보는 판정이 여기 모인다."""
    errors: list[tuple[int, str]] = []
    # G11 — 펜스 코드 블록에 언어를 명시한다 (MD040)
    fence = None
    for i, line in enumerate(lines[start:], start=start + 1):
        m = MD_FENCE.match(line)
        if not m:
            continue
        if fence:
            if m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            continue
        fence = m.group(1)
        if i not in quoted and not line.strip()[len(m.group(1)):].strip():
            errors.append((i, "G11 펜스 코드 블록에 언어를 명시한다 (MD040) — 예 ```text"))

    # G12 — 긴 문서는 목차 절을 둔다
    headings = [(ln, MD_HEADING.match(line).group(2).strip()) for ln, line in rows if MD_HEADING.match(line)]
    if len(body) > GENDOC_TOC_MIN and not any(h == GENDOC_TOC_HEADING for _, h in headings):
        errors.append((first, f"G12 본문 {len(body)}줄이 {GENDOC_TOC_MIN}줄을 넘는데 `{GENDOC_TOC_HEADING}` 절이 없다 "
                              "(ISO/IEC/IEEE 26514:2022 9.10.5) — kb_lib.gendoc_toc 를 쓴다"))

    # G13 — 링크의 경로와 앵커가 생성물이 놓이는 위치 기준으로 실재한다
    anchors = {a for _, h in headings for a in [slug(h)]} | md_anchors(lines)
    doc_dir = os.path.dirname(str(path))
    for ln, line in rows:
        for dest in find_links(MD_CODE_SPAN.sub(" ", line)):
            if not dest or MD_SCHEME.match(dest):
                continue
            target, _, frag = dest.partition("#")
            if not target:
                if frag and frag not in anchors:
                    errors.append((ln, f"G13 없는 앵커 ({dest}) — 이 문서의 제목 slug 에 #{frag} 가 없다"))
                continue
            if exists is None:
                continue
            rel = os.path.normpath(target[1:] if target.startswith("/") else os.path.join(doc_dir, target))
            if not exists(rel):
                errors.append((ln, f"G13 깨진 링크 ({dest}) — {rel} 가 없다. 생성물은 전 패키지를 한 파일로 합치므로 "
                                   "파일명 상대 링크가 성립하지 않는다. 문서 안 앵커나 저장소 루트 기준 경로(`/`로 시작)로 적는다"))
    return errors


def _gendoc_prose_errors(path, text: str, rows: list, quoted: set) -> tuple[list, list]:
    """G15·G16·G18 의 위반과 G17 후보 → (errors, g17). 넷 다 산문 조각을 훑으므로 한 자리에 둔다."""
    errors: list[tuple[int, str]] = []
    # G15 — 비율은 n/d = p.p%. 분모 없는 백분율을 쓰지 않는다. 목표 표기(G16)는 값이 아니라 기준이므로 뺀다
    heading_lines = {ln for ln, line in rows if MD_HEADING.match(line)}
    for ln, seg in prose_segments(text):
        if ln in quoted or ln in heading_lines:  # 제목은 이름이지 측정이 아니다
            continue
        seg = MD_LINK_TEXT.sub(" ", seg)  # 링크 텍스트도 이름이다 — 목차의 라벨이 백분율을 담을 수 있다
        for m in _GENDOC_PCT.finditer(seg):
            before = seg[:m.start()]
            if "목표" in before[-24:]:
                continue
            if not _GENDOC_PCT_OK.search(before):
                errors.append((ln, f"G15 분모 없는 백분율 `{m.group(0)}` — `n/d = p.p%` 꼴로 적는다 (kb_lib.pct)"))
            elif "." not in m.group(1) or len(m.group(1).split(".")[1]) != RATIO_DIGITS:
                errors.append((ln, f"G15 백분율의 소수 자릿수는 {RATIO_DIGITS} 이다 — `{m.group(0)}` (kb_lib.pct)"))

    # G16 — 목표 표기는 `(목표 <값>)` 한 꼴로 통일한다. "이 수치에 목표를 붙여야 하는가"는 사람 판단으로 남기고
    # 이미 쓰인 표기가 갈렸는지만 기계 판정한다 — 콜론 변형 `(목표: …)`은 그 밖의 전부와 다른 표기다
    for ln, seg in prose_segments(text):
        if ln in quoted:
            continue
        if GENDOC_TARGET_BAD_RE.search(seg):
            errors.append((ln, f"G16 목표 표기가 `(목표 <값>)` 꼴이 아니다 — 콜론 없이 값을 바로 잇는다 (STYLEGUIDE §9): "
                                f"{seg.strip()[:80]}"))

    # G18 — 산문은 단정 서술형이다 (STYLEGUIDE §0). 인용해 옮긴 단위 지식 본문은 원본이 같은 게이트를 이미 통과했다
    errors += [(ln, why) for ln, why in check_prose(path, text)[0] if ln not in quoted]

    # G17(보고 전용) — 시점 의존 표현 후보. 제목·표 헤더 행·인용 구역은 이름/원문이지 측정이 아니라서 뺀다
    # (G15 의 제목·링크 텍스트 제외와 같은 근거). 게이트는 이 목록을 보지 않는다
    header_row_lines = {block[0][0] for block in _gendoc_tables(rows)
                        if len(block) >= 2 and re.fullmatch(r"\|[\s:|-]+\|", block[1][1].strip())}
    g17: list[tuple[int, str]] = []
    for ln, seg in prose_segments(text):
        if ln in quoted or ln in heading_lines or ln in header_row_lines:
            continue
        seg2 = MD_LINK_TEXT.sub(" ", seg)
        for m in GENDOC_TIME_WORD_RE.finditer(seg2):
            g17.append((ln, f"G17 시점 의존 표현 후보 `{m.group(0)}` — 값 대신 쓰였는지 사람이 판단한다 (STYLEGUIDE §9): "
                            f"{seg2.strip()[:80]}"))
    return errors, g17


def check_gendoc(path, text: str, exists=None) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    """생성 마크다운 규약 G1~G16·G18 중 기계 판정이 되는 것과 G17 후보 → (errors, g17_candidates).

    check_prose 와 같은 모양(게이트/보고 분리)으로 낸다 — errors 는 게이트가 `FAIL [gendoc] <파일>:<줄>: <근거>` 로
    찍는다. g17_candidates 는 보고 전용이고 게이트는 보지 않는다 — "값 대신 쓰였는가"를 기계로 못 가르기 때문이다
    (2026-09-29 오탐률 측정, GENDOC_TIME_WORD_RE 주석). exists 는 `경로 → bool` 로 링크 대상의 실재를 판정한다
    (G13). 없으면 문서 안 앵커만 본다.
    """
    errors: list[tuple[int, str]] = []
    lines = text.split("\n")
    start = frontmatter_end(lines)
    while start < len(lines) and not lines[start].strip():  # frontmatter 뒤의 빈 줄은 본문 앞이다
        start += 1
    body = lines[start:]
    while body and not body[-1].strip():
        body.pop()
    rows = list(md_lines(lines))
    quoted = gendoc_quoted_lines(lines)
    first = start + 1

    # 규칙군마다 함수 하나다 — 머리 블록 · 뼈대(제목·표) · 블록(펜스·목차·링크) · 산문(비율·목표·문체·시점).
    # 합계를 정렬해 내므로 군의 순서가 결과를 바꾸지 않는다 (판정은 군 안에서만 순서를 갖는다).
    errors += _gendoc_head_errors(body, first, rows)
    errors += _gendoc_outline_errors(rows, quoted)
    errors += _gendoc_block_errors(path, lines, start, body, first, rows, quoted, exists)
    prose_errors, g17 = _gendoc_prose_errors(path, text, rows, quoted)
    errors += prose_errors
    return sorted(errors), sorted(g17)


# ── 코드의 추출 (extract — p7-code-extraction-direction · p7-code-links-on-file-composite, 유저 승인 2026-09-30) ──────
# 코드가 원본이고 파일 항목(모듈 항목·질의 항목)은 생성물이다(Q191-a). 규약의 단일 정의 위치가 여기이고 추출기(tools/extract.py)와 게이트가 같은 것을 읽는다.
#   등록부   소스 파일 옆의 사이드카 `<소스>.chunks.yml` — 한정 이름 → uuid 의 원본. 손으로 쓰는 것은 정체성(uuid)과
#            파일 단위 링크(refines·serves)뿐이고, 신설 uuid·소스 시각·소스 해시는 추출기가 더한다. 사이드카를 소스 옆에
#            두는 까닭은 둘이다 — 생성 트리(kb/dev/artifact/)는 바이트 동일 비교 대상이라 손 파일을 둘 수 없고,
#            소스와 같은 디렉토리에 있어야 이동·개명이 한 diff 에 들어온다
#   한정 이름 `module`(코드 파일의 모듈 항목) · `query:<질의 파일 stem>`(질의 항목) — 함수·클래스·절은 항목이 아니다(Q191-a)
#   생성물   kb/dev/artifact/<모듈>/ 의 단위 지식 전부. 손으로 고치면 게이트 `extract-drift` 가 거부한다
EXTRACT_ACTOR = "process:extract"     # generated.by — 역할이 아니라 프로세스다. writer 검사 대상 밖이다 (validate check_writer)
# `artifact` 의 `verified` 는 사람 검토가 아니라 **테스트 통과**다 (p7-code-extraction-direction "도장"). 도장의 자리는
# 등록부의 `tested: {rev, at, source_hash}` 이고 추출기가 `source_hash` 가 지금 소스와 같을 때만 `verified` 를 낸다 —
# 소스가 도장 뒤에 바뀌면 `verified` 가 빠져 수정 뒤 미검증이 되고 재검증이 자동이다. 사람 도장은 결정·요구에 남는다.
STAMP_ACTOR = "process:bazel-test"    # verified.by — 판정 주체가 사람에서 게이트로 바뀐 자리다
STAMP_KEY = "tested"                  # 등록부의 도장 필드
EXTRACT_ROOT = KB_DEV + "/artifact"   # 생성 단위 지식이 사는 곳 — 파일 하나 = 패키지 하나
EXTRACT_REGISTRY_SUFFIX = ".chunks.yml"  # 등록부 사이드카 — tools/kb_lib.py → tools/kb_lib.chunks.yml
# 인용 구역 — 생성 단위 지식이 소스에서 그대로 옮긴 자리. 생성기는 원문을 고쳐 쓰지 않는다(p7-code-extraction-direction).
# 산문·첨가·목록 게이트는 코드 펜스 안을 이미 판정하지 않으므로(prose_segments·md_lines) 이 표지는 그 사실의 선언이다.
SOURCE_QUOTE_OPEN = "<!-- 인용 시작: 소스 파일에서 그대로 옮긴 코드 — 생성기는 원문을 고쳐 쓰지 않는다 -->"
SOURCE_QUOTE_CLOSE = "<!-- 인용 끝 -->"

# ── 본문 토큰 수의 상한 — 지식 종류별 프로파일 파라미터 (STYLEGUIDE §4, 결정 p1-chunk-unit-is-tokens) ───────────
# 크기의 단위는 줄이 아니라 **토큰**이다 (유저 결정 2026-10-01). 줄 상한(42·200)은 폐지됐고 숫자는 측정이 정한다 —
# 컨텍스트 예산은 저작 산문의 줄당 토큰 중앙값 × 옛 200줄 = 5,418(42×129)이고, 저작 산문의 단위 지식 상한은 그 예산의
# 1/5 에 가장 가까운 42의 배수 1,092(42×26)다. "한 번에 4~5개를 조망한다"는 42줄의 옛 근거를 같은 계수기로 옮긴
# 값이다 — 숫자가 아니라 도출이 규칙이다.
# `artifact`·`memory` = 2,856(42×68): 코드의 줄당 토큰 × 200줄. 두 지식 종류의 본문은 저작이 아니라 소스·실행의
# 인용이라 저작 산문의 예산이 인위적 분할을 부른다 — 함수를 쪼개는 것은 지식이 코드를 망가뜨리는 것이다.
# "청크 하나가 컨텍스트 한 창을 넘지 않는다"가 이 상한의 뜻이다.
                       # 선언한다(축 파일) — append-only 기록(판정 로그 등)의 소급 분할은 기록을 다시 쓰는 일이라 면제가 유일한 해소다
TOKEN_LIMIT_MULTIPLE = 42  # 상한은 42의 배수다 (유저 결정 2026-10-01) — 42줄의 옛 도출이 이 배수로 남았다
CONTEXT_TOKEN_BUDGET = TOKEN_LIMIT_MULTIPLE * 129  # 5,418 — 컨텍스트 예산 (옛 200줄의 같은 계수기 환산)
MAX_BODY_TOKENS = TOKEN_LIMIT_MULTIPLE * 26  # 1,092 — 저작 산문의 기본 상한 (예산 ÷ 5)
BODY_TOKEN_LIMITS = {"artifact": TOKEN_LIMIT_MULTIPLE * 68, "memory": TOKEN_LIMIT_MULTIPLE * 68}  # 2,856


def body_token_limit(plane: str | None) -> int:
    """지식 종류의 본문 토큰 수 상한 — 표에 없으면 기본 1,092 다. 이 함수가 단일 판정처다.

    shape(kb/ontology/shapes/token-budget-shapes.ttl)는 이 표의 RDF 표현이고 게이트 `token-budget`
    (validate check_token_budget)이 둘의 동일성을 강제한다 — `residency` 와 같은 형이다 (M1 단일 정의 위치).
    """
    return BODY_TOKEN_LIMITS.get(plane or "", MAX_BODY_TOKENS)
