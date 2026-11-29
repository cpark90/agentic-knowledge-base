---
id: https://agentic-knowledge-base.dev/id/chunk/b979a455-9004-4e4f-ab9f-f10ddcca463b
type: decision
level: concrete
title_ko: 규범 문서 규약 — 동시 편집 증거의 상한과 자리
title: Normative-document conventions — Bound and place of co-edit evidence
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-host-env-isolated, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-24T03:40:23+09:00}
verified: [{by: orchestrator/claude-opus-5-5, at: 2026-10-24T03:40:23+09:00}]
layer: methodology
part_of: https://agentic-knowledge-base.dev/id/composite/59017e3e-2652-43b4-9918-0b6b91e8dce3
---
**규약** — `p10-co-edit-evidence-from-small-commits`의 결론을 규범 문서에 싣는 문장이다.

규약: [지킴] **동시 편집 증거는 바뀐 파일이 20개 이하인 커밋에서만 뽑는다.** 쌍은 `bazel run` 모드가 git에서 뽑아 `memory` 지식 종류의 관측으로 고정하고, 링크 후보 뷰와 증거 기록은 그 관측만 읽는다.
