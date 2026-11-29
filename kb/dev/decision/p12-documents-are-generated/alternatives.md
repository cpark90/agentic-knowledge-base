---
id: https://agentic-knowledge-base.dev/id/chunk/220f6469-138a-4eb8-aa89-acbe3175cc9c
type: decision
level: logical
title_ko: 문서를 산출물로 저장하고 동기화하는 안은 배제한다
title: Storing documents as artifacts and syncing them is ruled out
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-25T13:48:52+09:00}
part_of: https://agentic-knowledge-base.dev/id/composite/66832e72-2baf-420e-876f-05120bb3184d
---
**대안**

- **문서를 산출물로 저장하고 지식과 동기화하는 안** — 배제. 동기화는 링크
  붕괴와 같은 문제를 문서 수준에서 다시 만드는데, 문서에는 suspect 상태도
  재검증 시점도 없어 검사 수단이 없다.
- **생성 시각·질의를 생략하는 안** — 배제. 사본이 원본으로 오인되면 감사
  증적이 근거를 잃는다.
