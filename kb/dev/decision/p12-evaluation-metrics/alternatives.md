---
id: https://agentic-knowledge-base.dev/id/chunk/295a5e09-7c60-4ebf-a9da-9a7b44b43f68
type: decision
level: logical
title_ko: 별도 계측과 고칠 대상 없는 지표의 기각
title: Rejecting extra instrumentation and metrics without a remedy
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: hci/claude-opus-5, at: 2026-09-10T19:40:00+09:00}
verified: [{by: orchestrator/claude-fable-5, at: 2026-09-11T18:20:00+09:00}]
part_of: https://agentic-knowledge-base.dev/id/composite/a4a5acea-aaed-4439-ac17-164495f5927c
---
**대안** — 평가를 위해 별도 계측을 붙이는 안. 기각 — 체계가 이미 산출하는 값(작업 집합, 매트릭스 빈 칸, 가정 상태)으로 잰다 (12.3절).

**대안** — 지표를 넓게 두는 안. 기각 — "낮으면 무엇을 고치는가"가 명확한 셋으로 제한한다. 고칠 대상이 없는 지표는 관찰이지 평가가 아니다 (12.3절).
