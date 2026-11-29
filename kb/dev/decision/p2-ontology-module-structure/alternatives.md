---
id: https://agentic-knowledge-base.dev/id/chunk/74911540-fabf-493e-b736-1e41c2998685
type: decision
level: logical
title_ko: 단일 파일과 지식 종류 일원화
former_title_ko: ["단일 파일과 plane 일원화"]
title: Single file, or forcing everything into planes
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-24T22:57:27+09:00}
part_of: https://agentic-knowledge-base.dev/id/composite/301046f4-6db7-42f5-aea0-ffe4599d4a15
---
**대안** — **온톨로지를 단일 파일로 두는 안.** 배제 — 변경률이 다른 것이 한 파일에 섞여 diff가 무의미해지고, 부분 import가 불가능해 어느 프로젝트든 전부를 싣는다.

**모든 개념을 지식 종류로 분류하는 안.** 배제 — 판정 방식이 없는 개념에 지식 종류를 붙이면 5.1절 정의가 무너진다.

**어휘와 추론 규칙을 한 모듈에 두는 안.** 배제 — 규칙 개정이 어휘 사용자 전부를 재검토 대상으로 만든다.
