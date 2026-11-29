---
id: https://agentic-knowledge-base.dev/id/chunk/84dbc611-a7b9-4944-a6d8-0b8b4716f9f3
type: decision
level: concrete
title_ko: 같은 한글 단어를 두 개념에 쓰지 않는다
title: No Korean word carries two concepts
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}, {resource: git:aeb0a58:chunks/decision/d-0025-one-word-one-concept.md, id: https://agentic-knowledge-base.dev/id/chunk-d0025, title_ko: "한 단어에 한 개념 — 동음 충돌 회피", title: "One word, one concept"}]
assumes: [https://agentic-knowledge-base.dev/id/asm-language-policy-holds, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-25T13:47:12+09:00}
verified: [{by: orchestrator/claude-opus-5-5, at: 2026-10-05T00:30:20+09:00}, {by: orchestrator/claude-opus-5-5, at: 2026-10-24T18:07:48+09:00}, {by: orchestrator/claude-opus-5-5, at: 2026-10-24T23:00:30+09:00}, {by: orchestrator/claude-opus-5-5, at: 2026-10-25T13:47:12+09:00}]
refines: [https://agentic-knowledge-base.dev/id/chunk/0c3ad8ca-9415-4261-a748-55d6db29f1c7]
supersedes: [https://agentic-knowledge-base.dev/id/chunk-d0025]
part_of: https://agentic-knowledge-base.dev/id/composite/727e4644-52bb-4880-bb4b-ba11d36469f1
composite: {id: https://agentic-knowledge-base.dev/id/composite/727e4644-52bb-4880-bb4b-ba11d36469f1, title_ko: 한 단어에 한 개념 — 동음 충돌 회피, title: One word, one concept}
---
**결론** — 같은 한글 단어를 두 개념에 쓰지 않는다. 충돌하는 자리마다 한쪽에
**다른 단어를 할당**해 1:1로 고정한다.

주요 할당 — 온톨로지는 T-Box(개체 집합은 "지식그래프"), 어휘는 개념 이름
집합(공리·규칙은 "형식화"), ODD는 운영 조건 명세 문서(에이전트 권한은
"적용 범위", 항목별 전제는 "가정"), 영역은 ODD가 정한 대상 영역(논의 범위는
"범위", 분야는 "분야"), 제약은 후보 링크 간 양립 조건(논리적 제한은 "공리",
요구사항은 "요구"), 요구는 `requirement` 지식 종류의 항목(체계에 대한 요구는
"입력"), 기준은 logical의 합격 기준, 검증은 명세 대비 확인(기계적인 것은
"검사"), 링크는 추적성 관계(문서 내 참조는 "참조"), 단위 지식은 토큰 상한의 최소
단위, 복합체는 `part-of` 묶음이다.

두 KB를 가르는 자리도 이 규칙으로 고정한다 — **시나리오·검증 목표·검증기는
V&V KB 전용**이고, 개발 KB의 대응물은 결정·요구·구현이라고 부른다. 상태를
가리키는 말도 갈라진다 — 전체 스냅샷은 "리비전", 적용 범위 × level 창으로 거른
지식 집합은 "작업 집합", 관측 기록은 "실행 기록"이다 (0.5절).
