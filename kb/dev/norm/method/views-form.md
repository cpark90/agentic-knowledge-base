---
id: https://agentic-knowledge-base.dev/id/chunk/dce0da5b-5dfc-4e15-9fa2-a43dc2bd7981
type: norm
level: logical
title_ko: docs/method.md 절 뷰의 이어짐 — 뷰의 형태는 생성 전에 고정된다
title: docs/method.md views section continued — the form of a view is fixed before generation
status: draft
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-24T01:17:27+09:00}
layer: methodology
part_of: https://agentic-knowledge-base.dev/id/composite/8fb872fb-34de-4823-8019-358e4f069652
continues: true
---
뷰의 **형태**는 생성 전에 고정된다. 머리 블록과 본문 서식, 수치 표기의 규약은
[`STYLEGUIDE.md` §9](../../../../STYLEGUIDE.md#9-생성-문서-bazel-binmd--생성-트리-파일)에 있고 게이트
`gendoc`이 그 규약을 강제한다. 근거 결정은
[`p12-generated-document-header`](../../decision/p12-generated-document-header/conclusion.md)와
[`p12-generated-document-form`](../../decision/p12-generated-document-form/conclusion.md),
[`p12-generated-documents-are-gated`](../../decision/p12-generated-documents-are-gated/conclusion.md)다.
