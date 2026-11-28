---
id: https://agentic-knowledge-base.dev/id/chunk/39b345d8-1e30-4562-b1af-fd06c950b2bc
type: decision
level: concrete
title_ko: 실행 기록과 검증 산출물은 태그 집합으로 분류한다
title: Run records and V&V artifacts are classified by tag sets
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}, {resource: git:aeb0a58:chunks/decision/d-0012-scene-situation-scenario.md, id: https://agentic-knowledge-base.dev/id/chunk-d0012, title_ko: "scene·situation·scenario 3분리", title: "Scene, situation, scenario separation"}]
assumes: [https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-11-29T00:21:14+09:00}
verified: [{by: orchestrator/claude-opus-5-5, at: 2026-10-06T11:26:48+09:00}, {by: orchestrator/claude-opus-5-5, at: 2026-10-24T19:32:48+09:00}, {by: orchestrator/claude-opus-5-5, at: 2026-11-29T00:21:14+09:00}]
refines: [https://agentic-knowledge-base.dev/id/chunk/8117429b-5245-4a0a-8628-a46fb78dd65d, https://agentic-knowledge-base.dev/id/chunk/0c3ad8ca-9415-4261-a748-55d6db29f1c7]
supersedes: [https://agentic-knowledge-base.dev/id/chunk-d0012]
part_of: https://agentic-knowledge-base.dev/id/composite/49901d72-dedc-4f2c-a4ca-5ab543eea90c
composite: {id: https://agentic-knowledge-base.dev/id/composite/49901d72-dedc-4f2c-a4ca-5ab543eea90c, title_ko: 분류는 분류 계층이 아니라 태그로 한다, title: Classification is by tags, not a hierarchy}
---
**결론** — 실행 기록과 검증 산출물의 분류는 **분류 계층이 아니라 태그**로 한다.
태그는 메타 속성이고 범주는 태그 집합이다. 범주는 서로 배타적일 필요가 없고,
태그 집합의 포함 관계가 범주의 포함 관계가 된다.

**태그는 범주를 갖고, 태그 값은 온톨로지 개념이어야 한다.** 범주 없이 두면
태그가 무한히 늘고 검색이 불가능해진다. 범주는 셋이고 값의 출처가 각각 다르다.

- **행위자** — 에이전트 카탈로그 역할·유저·외부 서비스 (`role:developer`)
- **조건** — ODD 속성과 값 (`env:offline`)
- **목적** — 고정 어휘 (regression / exploration / acceptance / performance /
  recovery)
- **결함 요인** — `defect` 어휘 (`factor:interaction/timing`)
- **출처** — 고정 어휘 (observed / designed / imported)
- **ODD 관계** — 고정 어휘 (inside / boundary / outside, 3.3절)
- **환경** — 검증 환경 계층 (unit / model / sil / hil / staging /
  production, 7.9절)
- **대상** — 고정 어휘 (product / agent)
- **level** — 정제 수준 (`level:logical`)

**범주 자체의 추가는 온톨로지 확장이고, 태그 값의 추가는 그 범주의 출처 어휘
확장이다.**

**태그 값 검사** (노트 0.5절) — `taggedWith` 값이 온톨로지 개념이 아니거나 범주에 등록되지 않았으면 `tag-shapes.ttl`(2026-09-26)이 거부하고 게이트 id는 `shacl`(tag)이다. 결함 요인 범주의 값은 2026-10-01에 `defect` 현상 개체로 등록됐다. 위반의 해소는 저작자가 값을 개념으로 바꾸는 것이다.

**태그를 다는 자리** (2026-11-28) — 태그는 frontmatter 키 `tags`로 적고 `chunk2kg`가 `taggedWith`로 방출한다. 지금 다는 것은 시나리오의 ODD 관계 하나이고, 시나리오마다 정확히 하나여야 한다(유저 답 Q232-a). 테스트 케이스는 그 값을 물려받는다. 시나리오의 결함 요인은 설계 의도라 `exposes`에 두고, 결함 요인 범주의 태그는 관측 전용이다(Q234-a). 관측에 결함 요인 태그를 다는 일은 fail 기록이나 무효 가정 관측이 쌓일 때 다시 정하고, 그때도 이미 있는 append-only 실행 기록은 태깅하지 않고 기록 시점부터 단다(Q233-a).
