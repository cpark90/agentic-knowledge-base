---
id: https://agentic-knowledge-base.dev/id/chunk/6a01679b-100b-4cb8-b3fe-5bc2cdcf5a8d
type: decision
level: concrete
title_ko: 규범 문서 규약 — 링크의 증거는 증거 기록이고 상태 전이 규칙이 그것을 읽으며 믿음 정도는 병기하고 동률만 깬다
title: Normative-document conventions — Link evidence is a ledger read by transition rules; belief sits alongside and only breaks ties
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-24T02:22:01+09:00}
verified: [{by: orchestrator/claude-opus-5-5, at: 2026-10-24T02:22:01+09:00}]
layer: methodology
part_of: https://agentic-knowledge-base.dev/id/composite/724d0dfe-3f2e-4bc6-bf43-8a3580b089d7
---
**규약** — `p9-evidence-ledger-with-belief`의 결론을 규범 문서에 싣는 문장이다.

규약: 실행 증거 | 검증기 결과는 개발 KB의 `satisfies` 후보가 가진 증거 기록에 지지 증거나 반박 증거로 적힌다. 링크가 아니라 증거 기록 항목이므로 방향 규칙은 유지된다
규약: 믿음 정도 | 믿음 정도는 증거 기록에서 계산해 후보와 링크 곁에 병기하고 선호의 동률을 깨지만, 상태 전이 규칙은 믿음 정도를 읽지 않는다 (Q90-a, Q109-b)
규약: 유저 결정과 판정 | 유저 결정은 서열 밖의 확정 권한이고 참조는 `Q-NNNN#Qn`이나 `legacy/<파일 이름>.md`다. 판정은 확신도와 함께 적히되 확정 근거가 아니고, 서열에서 공동 커버 다음, 임베딩 앞에 선다 (Q111-a, Q118-a)
