---
id: https://agentic-knowledge-base.dev/id/chunk/c107c57b-16b1-4433-84d6-091ed25bcf08
type: artifact
level: executable
title_ko: metrics 의 후방 추적 잔여 목록에 결정이 없고 살아 있는 결정은 요구에 닿아 plane_direction_test 가 PASS 다
title: The backward-trace residue list in metrics contains no decision, the live decisions reach a requirement, and plane_direction_test passes
status: draft
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
refines: [https://agentic-knowledge-base.dev/id/chunk/e1cc9b56-b318-4f5a-8c98-4af5e9a655e7]
generated: {by: vnv/claude-sonnet-5-5, at: 2026-11-29T11:31:52+09:00}
layer: process
verifies: [https://agentic-knowledge-base.dev/id/chunk/5e66ed6e-bc41-4da5-b863-a928f146a7bc, https://agentic-knowledge-base.dev/id/chunk/44a05a81-0490-4725-a114-8d42143fdc0e]
restored: [https://agentic-knowledge-base.dev/id/chunk/5e66ed6e-bc41-4da5-b863-a928f146a7bc, https://agentic-knowledge-base.dev/id/chunk/44a05a81-0490-4725-a114-8d42143fdc0e]
verified: [{by: vnv/claude-sonnet-5-5, at: 2026-11-29T11:31:52+09:00}]
---
**검증기** — 생성 뷰 하나와 분석 시점 고정물 하나를 자극으로 쓴다.

**자극** — `//kg:metrics` 의 `후방 추적 귀속 (CQ20)` 절과 `defs/tests/BUILD.bazel` 의 고정물 `bad_plane_dir`(결정이 `contract` 를 `refines`)이다. 경계값으로 deprecated 결정 `p14-adoption-stages`(`p14-stage-pass-conditions` 가 `supersedes`)가 있다. 수치는 생성물에서 읽는다.

```yaml
metrics:   {line: "요구로 거슬러 오르는 비요구 단위 지식(관측·주석·규범 절·열린 후보 제외)", residue_line: "요구로 거슬러 오르지 않는 비요구 단위 지식"}
residue:   # status ≠ deprecated ∧ ¬reaches_req — 목록 줄의 경로에 결정 항목이 없다
excluded:  {p14-adoption-stages: deprecated}     # 이력 — r-010 의 대상이 아니다
fixture:   {bad_plane_dir: "plane 단방향 위반"}
```

**기대** — `plane_direction_test` 가 PASS 다. `bazel build //kg:metrics` 가 성공하고 잔여 `d − n` 을 낸 목록 줄에 결정이 없다. 관측·주석·규범 절·열린 후보는 분모에서 빠지므로 잔여에 남는 것은 그 밖의 단위 지식뿐이고, 잔여에 살아 있는 결정이 나타나면 r-010 위반이다. 두 명령의 종료 코드는 0 이다.

**실행 명령** — `bazel test //defs/tests:plane_direction_test && bazel build //kg:metrics`

**판정 범위** — 귀속은 전수 계산이라 표본 추출이 없다. deprecated 결정은 "상태를 거르지 않으면 위반으로 보이는" 경계값이다. 잔여의 지식 종류 대조는 vv_run 밖이라 기대 절에 측정을 남긴다.

**검증 대응물** — 이 검증기는 `defs/kb.bzl`과 `tools/metrics.py`의 항목을 `verifies` 한다. 끝은 그 파일의 모듈 항목(`module.md`)이다. 반면 옮기기 전 테스트 케이스가 `verifies` 하던 결정 `p10-link-types`의 결론은 `concrete` 수준이라, 같은 수준끼리만 잇는 규칙에 따라 이 검증기의 끝이 되지 않는다.
