---
id: https://agentic-knowledge-base.dev/id/chunk/07d19d32-971d-4e08-89c4-f4d985d4471b
type: contract
level: logical
title_ko: 본문이 지식 종류 토큰 상한을 넘으면 단위 지식 검사와 shape 둘 다에서 거부되고 커밋된 단위 지식은 전부 상한 이하다
former_title_ko: ["본문이 plane 토큰 상한을 넘으면 청크 검사와 shape 둘 다에서 거부되고 커밋된 청크는 전부 상한 이하다", "본문이 지식 종류 토큰 상한을 넘으면 지식 항목 검사와 shape 둘 다에서 거부되고 커밋된 지식 항목은 전부 상한 이하다"]
title: A body over the plane's token limit is rejected by both the chunk lint and the shape and every committed chunk is within it
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-tokenizer-lock-holds, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: vnv/claude-opus-5-5, at: 2026-10-25T13:46:23+09:00}
refines: [https://agentic-knowledge-base.dev/id/chunk/14414342-1e2f-4f00-a100-8c18642d0ebd]
---
**합격 기준** — 기준 종류는 **임계**다. 모든 단위 지식에 대해 `본문 토큰 수 ≤ plane 상한`이 성립한다. 상한은 저작 산문 1,092, `artifact`·`memory` 2,856이다. 본문 토큰 수는 frontmatter와 앞뒤 빈 줄을 뺀 나머지를 고정된 `o200k_base`로 센 값이고 `agt:tokenCount`와 같다.

**판정 술어**

- 음성(검사기): 본문이 상한보다 1토큰 많은 `.md`를 `python3 tools/chunk_lint.py --chunks <파일>`에 넣으면 `FAIL [chunk] <파일>: 본문 <n>토큰 > <상한>토큰 — 분할하라`로 끝나고 종료 코드가 1이다.
- 음성(shape): 같은 파일의 head 조각에서 `agt:tokenCount <n>`이 지식 종류별 `…Chunk` shape(`token-budget-shapes.ttl`)의 `sh:maxInclusive`에 걸려 `//kg:gate_test`가 FAIL이다.
- 양성: `bazel test //kb/dev:lint_test //kb/vv:lint_test //kg:gate_test`가 PASS다. 단위 지식 타깃의 빌드 검증 액션 `KbChunkLint`도 같은 검사를 돈다.
- 임계값이 정의된 두 위치인 `tools/kb_lib.py`의 `BODY_TOKEN_LIMITS`와 `token-budget-shapes.ttl`의 `sh:maxInclusive`가 지식 종류마다 같은 값이고, 게이트 `token-budget`이 그 동일성과 계수기 어휘 파일의 sha256을 본다.

**등급** — B다. 판정은 기계가 하되 단위 지식 검사와 shape 검증의 실행 비용이 있다.

기준의 대상은 `kb/dev`·`kb/vv`의 모든 `.md` 단위 지식이고 판정의 원본은 `tools/chunk_lint.py`와 `kb/ontology/shapes/token-budget-shapes.ttl`이다.
