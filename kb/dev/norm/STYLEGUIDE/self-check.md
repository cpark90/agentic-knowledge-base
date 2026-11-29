---
id: https://agentic-knowledge-base.dev/id/chunk/b4a5a866-d501-4864-b186-5f5ca6cc3f3c
type: norm
level: logical
title_ko: STYLEGUIDE.md 절 — 셀프체크
title: STYLEGUIDE.md section — Self-check
status: draft
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-04T02:46:23+09:00}
layer: methodology
part_of: https://agentic-knowledge-base.dev/id/composite/d89e56dd-ab90-487d-8553-8075ad75e7f8
heading: 셀프체크
depth: 2
numbered: false
---
```bash
bazel test //...    # 반드시 PASS. FAIL이면 게이트가 아니라 산출물을 고친다
```
