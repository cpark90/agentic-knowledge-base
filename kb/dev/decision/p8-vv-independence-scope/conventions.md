---
id: https://agentic-knowledge-base.dev/id/chunk/6ac11b08-ab2c-44d7-92de-932c45bdd1aa
type: decision
level: concrete
title_ko: 규범 문서 규약 — 두 KB는 서로 읽기만 허용하고 기준은 요구를 거쳐 고치며 저장도 분리한다
title: Normative-document conventions — The two KBs allow only cross-reading, criteria change only via requirements, and storage is separated
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-24T01:18:59+09:00}
layer: methodology
part_of: https://agentic-knowledge-base.dev/id/composite/a6634f6f-503c-4e74-8aa1-08d272e2a38e
---
**규약** — `p8-vv-independence-scope`의 결론을 규범 문서에 싣는 문장이다.

규약: 독립성 | 개발 역할은 V&V KB에 쓸 수 없고, 기준은 요구를 고쳐서만 고친다. 저장은 `kb/vv/`로 분리하고, 의존은 V&V에서 개발로 향하는 한 방향이다
