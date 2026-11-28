---
id: https://agentic-knowledge-base.dev/id/chunk/3d9113b2-8711-4452-9a90-6f0074021774
type: decision
level: concrete
title_ko: 규범 문서 규약 — 설계 공간 파일은 후보 링크와 양립 제약을 담는다
title: Normative-document conventions — The -space file holds candidate links and compatibility constraints
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-11-28T22:11:32+09:00}
layer: methodology
part_of: https://agentic-knowledge-base.dev/id/composite/77fa385a-9aa6-406f-b72f-bb966f6c42f8
---
**규약** — `p9-design-space-file`의 결론을 규범 문서에 싣는 문장이다.

규약: `-space` 파일에는 **변수**와 **후보**, **제약**을 쓴다. 변수는 링크가 필요한 항목이고, 후보는 도착점 집합이며, 제약은 양립 조건이다. 추상 수준에서는 변수까지, 논리 수준에서는 후보와 제약까지 채운 상태다.

규약: 실질 변경(`generated.at`) 없이 30일이 지난 열린 공간은 orchestrator가 묶어 question으로 올리고, 유저는 공간마다 후보 하나로 닫을지 열어 둘지 고른다. 상태 어휘는 넓히지 않는다(Q210-a). 대상은 `grep -l '^status: open$' space/*-space.md`가 내는 파일을 `generated.at` 순으로 늘어놓아 고른다.
