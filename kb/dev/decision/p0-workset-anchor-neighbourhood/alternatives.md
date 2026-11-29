---
id: https://agentic-knowledge-base.dev/id/chunk/8c364a4e-b8f5-49d2-ae9b-2650ede319ed
type: decision
level: logical
title_ko: 적용 범위·수준 창만의 정의와 고정 요약의 기각
former_title_ko: ["스코프·수준 창만의 정의와 고정 요약의 기각"]
title: Rejecting scope-and-window-only definition and fixed summaries
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-24T22:57:27+09:00}
layer: methodology
verified: [{by: orchestrator/claude-fable-5, at: 2026-09-11T18:20:00+09:00}, {by: orchestrator/claude-opus-5-5, at: 2026-10-24T22:57:27+09:00}]
part_of: https://agentic-knowledge-base.dev/id/composite/0e7f41dc-e010-4c71-809f-51535f17e6ce
---
**대안** — 0.5절 원문대로 "스코프 × 수준 창"만으로 정의하는 안. 기각 — 측정상 예산의 세 배이며, 규모가 커지면 어느 적용 범위도 예산을 지키지 못한다.

**대안** — 작업 집합을 사람이 재단한 요약으로 두는 안. 기각 — 11.3절: 요약을 매번 사람이 재단하면 그 재단이 인지 결함의 원인이 된다. 앵커는 작업이 주는 것이지 사람이 고르는 요약이 아니다.

**대안** — 앵커 없이도 본문을 펼치는 안(전체 목록 + 상위 N개 본문). 기각 — 무엇이 상위인지 정할 기준이 앵커 없이는 없다. 앵커 없는 요청에는 접힌 라벨 목록만 준다.
