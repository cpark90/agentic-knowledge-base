---
id: https://agentic-knowledge-base.dev/id/chunk/75568b7e-3fa2-40ab-8458-bab2f17afdb6
type: decision
level: logical
title_ko: 넘기지 않으면 편집 컨텍스트는 무엇에 근거해 쓰는지 모른다
title: Without handoff the edit context does not know what it is writing from
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: claude/fable-5, at: 2026-09-10T18:00:00+09:00}
part_of: https://agentic-knowledge-base.dev/id/composite/65989bd8-c9ca-4659-8069-5b9913ce7b7e
---
**근거** (노트 10.3절) — 세 컨텍스트로의 분해는 표준 편집 인터페이스의 결함(검사·계획·실행의 혼재)에 대한 대응이며 실증적으로 우월하다. 그러나 분해 자체가 링크를 만들지는 않는다 — 읽기 집합을 넘기지 않으면 편집 컨텍스트는 자기가 무엇에 근거해 쓰는지 모르고, **링크는 생기지 않는다.** 인수인계가 구축의 전제다.

편집 지시가 provenance에 남으면 "왜 이렇게 바뀌었는가"가 `refines` 링크의 근거 속성이 된다 (9.10절). 의도를 모델 내부에 학습시키는 접근과 달리, 이 체계는 **의도를 지식으로 외부화한다.**
