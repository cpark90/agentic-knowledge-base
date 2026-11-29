---
id: https://agentic-knowledge-base.dev/id/chunk/dedc8e99-5853-4e24-9d64-adb22f0c0da4
type: decision
level: concrete
title_ko: 평가는 체계가 이미 산출하는 세 값으로 측정한다
title: Evaluation measures three values the system already produces
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}, {resource: git:aeb0a58:chunks/decision/d-0145-evaluation-metrics.md, id: https://agentic-knowledge-base.dev/id/chunk-d0145, title_ko: "평가의 세 측정 단위", title: "Three units of evaluation measurement"}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: claude/fable-5, at: 2026-10-24T18:07:48+09:00}
verified: [{by: orchestrator/claude-opus-5-5, at: 2026-10-06T00:03:22+09:00}, {by: orchestrator/claude-opus-5-5, at: 2026-10-24T18:07:48+09:00}]
refines: [https://agentic-knowledge-base.dev/id/chunk/5fa5f214-c074-42b7-b2a1-fadba6620193, https://agentic-knowledge-base.dev/id/chunk/f87ff3b1-40e7-4a23-827b-735744f377f9]
supersedes: [https://agentic-knowledge-base.dev/id/chunk-d0145]
part_of: https://agentic-knowledge-base.dev/id/composite/a4a5acea-aaed-4439-ac17-164495f5927c
composite: {id: https://agentic-knowledge-base.dev/id/composite/a4a5acea-aaed-4439-ac17-164495f5927c, title_ko: 평가의 세 측정 단위, title: Three units of evaluation measurement}
---
**결론** — 평가의 측정을 셋으로 둔다. 셋 다 체계가 이미 가진 구조에서
읽어내며 별도 계측을 붙이지 않는다.

- **인지능력** — 입력 정보 누락률. 입력은 `agt:Workset`이다
- **추적 커버리지** — 링크 없는 항목 비율. 9.7절 추적 매트릭스의 빈 칸
- **가정 건전성** — `invalidated`·`unverified` 비율. 6.5절 상태 집계

미확정: 어느 지표가 게이트이고 어느 것이 관측인가. 상세는 `https://agentic-knowledge-base.dev/id/chunk/6c26f560-f346-44d7-9a8f-32ade0458dfa`다.
