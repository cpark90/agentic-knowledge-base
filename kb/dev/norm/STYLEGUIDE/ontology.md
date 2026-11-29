---
id: https://agentic-knowledge-base.dev/id/chunk/a09909f7-233c-4bd9-98b0-b73d63b7e567
type: norm
level: logical
title_ko: STYLEGUIDE.md 절 — 온톨로지 (`kb/ontology/**/*-ontology.ttl`)
title: STYLEGUIDE.md section — Ontology
status: draft
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-25T13:47:12+09:00}
layer: methodology
part_of: https://agentic-knowledge-base.dev/id/composite/2800f927-f3b7-4d10-93ae-2f284455fd32
composite: {id: https://agentic-knowledge-base.dev/id/composite/2800f927-f3b7-4d10-93ae-2f284455fd32, title_ko: STYLEGUIDE.md의 T-Box·ODD 절 묶음, title: STYLEGUIDE.md T-Box and ODD section group, part_of: https://agentic-knowledge-base.dev/id/composite/d89e56dd-ab90-487d-8553-8075ad75e7f8, ordered: [https://agentic-knowledge-base.dev/id/chunk/a09909f7-233c-4bd9-98b0-b73d63b7e567, https://agentic-knowledge-base.dev/id/chunk/8f4162b9-68d4-40c1-8ad8-7739d4a66679, https://agentic-knowledge-base.dev/id/chunk/0b555d8a-5dc3-4637-a69e-56692853c280]}
heading: 온톨로지 (`kb/ontology/**/*-ontology.ttl`)
depth: 2
items: [p2-ontology-file-is-a-chunk#1, p2-ontology-file-is-a-chunk#2, p0-notation-format#2 + p0-genus-differentia-definition, p2-competency-questions#1, p1-chunk-unit-is-tokens#2, p2-ontology-ttl-layout#1, p2-ontology-ttl-layout#2, p0-agt-namespace#1 + p2-ontology-module-structure, p0-skos-label-synonyms#1]
---
온톨로지의 파일 하나는 단위 지식 하나이고 디렉토리 하나는 모듈 하나이며, 그 모듈은 Bazel 패키지다.
