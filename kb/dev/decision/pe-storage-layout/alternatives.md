---
id: https://agentic-knowledge-base.dev/id/chunk/0ada58bb-091b-4c72-93ff-1b50fdcf09ea
type: decision
level: logical
title_ko: 별도 저장소 분리의 보류
title: Deferring separation into repositories
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-repo-layout-holds, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-24T22:57:27+09:00}
verified: [{by: orchestrator/claude-fable-5, at: 2026-09-11T18:20:00+09:00}, {by: orchestrator/claude-opus-5-5, at: 2026-10-24T22:57:27+09:00}]
part_of: https://agentic-knowledge-base.dev/id/composite/6d696b3f-6d63-476e-bb56-65f27d8d2ed5
---
**대안** — `vv/`를 별도 저장소로 두는 안(8.5절이 허용). 보류 — 이 저장소는 같은 저장소의 별도 최상위 패키지를 택했다. 게이트 하나로 두 KB를 검사하고, 독립성은 visibility·적용 범위로 강제한다 (유저 결정 2026-09-10).
