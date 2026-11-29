---
id: https://agentic-knowledge-base.dev/id/chunk/88ad7843-4bd9-492c-a593-50d27d8fa28c
type: norm
level: logical
title_ko: STYLEGUIDE.md 절 — 지식 (`kb/{dev,vv}/**/*.md`)
title: STYLEGUIDE.md section — Knowledge chunks
status: draft
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-25T12:41:08+09:00}
layer: methodology
part_of: https://agentic-knowledge-base.dev/id/composite/13aabe2b-eafb-483d-99b3-5f7df59be660
composite: {id: https://agentic-knowledge-base.dev/id/composite/13aabe2b-eafb-483d-99b3-5f7df59be660, title_ko: STYLEGUIDE.md의 A-Box 절 묶음, title: STYLEGUIDE.md A-Box section group, part_of: https://agentic-knowledge-base.dev/id/composite/d89e56dd-ab90-487d-8553-8075ad75e7f8, ordered: [https://agentic-knowledge-base.dev/id/chunk/88ad7843-4bd9-492c-a593-50d27d8fa28c, https://agentic-knowledge-base.dev/id/chunk/cb02e75a-2eae-491b-b218-2aed365fda2f]}
heading: 지식 (`kb/{dev,vv}/**/*.md`)
depth: 2
items: [p0-terms-from-glossary#2, pe-three-layer-binding#1, p2-trust-tier-from-generated-and-verified#1, pe-three-layer-binding#2 + pe-storage-layout, p0-iri-design#1, p1-chunk-unit-is-tokens#3 + p4-one-file-one-topic, {규약: p7-dev-plane-substance#1, 하위: [p7-alternatives-mandatory#1, p7-commentary-form#1, p0-run-is-an-append-only-memory-chunk#1, p0-run-is-an-append-only-memory-chunk#2, p7-dev-plane-substance#2]}, p4-composite-declared-in-frontmatter#1 + p4-composite-as-part-of, p0-service-is-a-three-layer-wiki#1, p4-composite-order-is-declared#1, p8-scenario-authoring#1, p4-three-empty-values#2, p0-premise-as-assumption#1, p4-one-file-one-topic#2, p4-compression-repeat-is-split-signal#1]
---
한 파일은 frontmatter(head)와 본문(assertion)으로 이루어지고, 형식은
[`docs/rules.md` §1](../../../../docs/rules.md#1-chunk--자립적-최소-지식-단위)에 있다. head 그래프는
`//kg:chunks_kg`가 생성하므로 `kg/`에 손으로 쓰지 않는다.
