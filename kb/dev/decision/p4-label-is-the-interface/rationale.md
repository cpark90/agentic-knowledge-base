---
id: https://agentic-knowledge-base.dev/id/chunk/96432531-4199-4168-9e9e-7347e5387ebf
type: decision
level: logical
title_ko: 라벨로 조망하고 본문으로 깊이를 얻는 것이 5,418토큰 예산의 사용법이다
title: Labels give the overview, bodies give the depth, within the 5,418-token budget
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-language-policy-holds, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-25T13:47:12+09:00}
verified: [{by: orchestrator/claude-opus-5-5, at: 2026-10-05T00:30:20+09:00}, {by: orchestrator/claude-opus-5-5, at: 2026-10-24T22:57:27+09:00}, {by: orchestrator/claude-opus-5-5, at: 2026-10-25T13:47:12+09:00}]
part_of: https://agentic-knowledge-base.dev/id/composite/004649e6-0eb9-42fb-b3dc-60c65883d906
---
**근거** (노트 4.4절)

- 1.1절 5,418토큰 예산에서 **라벨 목록이 조망을, 선택된 본문이 깊이를** 담당한다.
  본문을 먼저 적재하면 4~5개 단위 지식으로 예산이 소진되어 조망이 서지 않는다.
- 라벨 대표성은 shape으로 검사할 수 없는 유일한 단위 지식 원칙이므로(4.4절 "접근
  가능한 상세"), 읽기 응답이 라벨을 쓰는 운용(5.3절)과 4.13절 라벨 대표성
  지표로만 강제된다.
- 라벨 실패를 분할 신호로 읽으면 단위 지식 품질 문제가 단위 지식 입도 문제로 환원되어
  같은 장치(4.10절 분할·병합)로 처리된다.
