---
id: https://agentic-knowledge-base.dev/id/chunk/dbba58ab-f612-47f1-8304-c07661d276f3
type: decision
level: logical
title_ko: 증거 기록을 그대로 두는 안과 확정을 믿음 정도의 임계로 바꾸는 안
title: Keeping the ledger unchanged, or settling by a belief threshold
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: orchestrator/claude-opus-5-5, at: 2026-10-24T02:22:01+09:00}
verified: [{by: orchestrator/claude-opus-5-5, at: 2026-10-24T02:22:01+09:00}]
layer: methodology
part_of: https://agentic-knowledge-base.dev/id/composite/724d0dfe-3f2e-4bc6-bf43-8a3580b089d7
---
**대안** — 옛 결정 `p9-evidence-ledger`를 그대로 두어 확률로 합산하지 않는 안은 기각했다. 유저가 지식 베이스의 확률화를 골랐고(Q87-b), 그 안은 믿음 정도를 둘 자리 자체를 막는다.

**대안** — 확정을 보정된 믿음 정도의 임계 통과로 바꾸는 안은 기각했다. 보정할 표본이 없어 임계가 근거 없는 수치가 되므로, 유저는 병기를 골랐고(Q90-a) 뒤에 동률 깨기만 더했다(Q109-b).

**대안** — 유저 결정을 증거 종류 서열의 맨 앞에 두는 안은 택하지 않았다. 서열은 확정 근거가 없을 때 후보를 정렬하는 기본 선호인 반면 유저 결정은 확정 자체이므로, 서열 안에 두면 확정 권한과 정렬 기준이 섞인다(Q111-a).
