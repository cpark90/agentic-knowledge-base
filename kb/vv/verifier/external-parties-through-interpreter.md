---
id: https://agentic-knowledge-base.dev/id/chunk/d90b710c-d4c4-44ef-8e79-380b371596b5
type: artifact
level: executable
title_ko: 메시지의 역할 어휘와 단일 작성자, 인터프리터가 만든 단위 지식의 verified 를 //kg:gate_test 와 //harness:channel_lint_test 가 판정한다
title: The role vocabulary and single writer of messages and the verified stamp on knowledge items made by the interpreter are judged by //kg:gate_test and //harness:channel_lint_test
status: draft
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-system-notes}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
refines: [https://agentic-knowledge-base.dev/id/chunk/e0eabf1c-ab57-47f1-b10e-870f8299aa26]
generated: {by: vnv/claude-opus-5-5, at: 2026-11-29T01:33:25+09:00}
layer: process
verifies: [https://agentic-knowledge-base.dev/id/chunk/ae6d4d38-8012-4802-9b53-8c33d4293291]
---
**검증기** — 기준 `external-parties-through-interpreter`의 불변식 B를 이미 도는 게이트 둘로 판정한다. 표본은 커밋된 지식 파일 전체와 실행 시점의 채널 디렉토리다.

**자극** — `//harness:channel_lint_test`는 하네스 루트 아래 메시지(`channel/to_<역할>/`·`channel/archive/`)와 질문지를 실행 시점에 읽고, `//kg:gate_test`의 writer 검사(`tools/validate.py`의 `check_writer`)는 head 그래프의 `generated.by`와 `verified`를 카탈로그의 역할·쓰기 권한과 대조한다.

**기대** — 두 타깃이 PASS이고 종료 코드가 0이다. 메시지의 from과 to는 `interpreter`와 `orchestrator` 가운데 서로 다른 둘이고, 옛 이름 `hci`는 `interpreter`로 읽힌다(`ROLE_ALIASES`). 어휘 밖 발신자는 `FAIL [channel] … 는 어휘 밖이다 (interpreter|orchestrator, 옛 이름 hci)`로, 수신함과 다른 to는 `단일 작성자 위반`으로, verified 없는 `interpreter/<모델>`·`hci/<모델>` 생성 단위 지식은 `FAIL [writer] … 쓰기 권한이 없다`로 끝난다.

**실행 명령** — `bazel test //kg:gate_test //harness:channel_lint_test`

**판정 범위** — 역할이 아닌 생성자의 단위 지식은 `info [writer]` 줄로만 세어진다. 채널의 `agt:ownedBy`와 코드 상수 `ROLES`의 대조는 판정 밖이며, 기준의 등급이 B에 머무는 까닭이 이 두 자리다. 음성 세 갈래는 이 검증기가 실행하지 않고 게이트 메시지 형식으로만 적는다.

**검증 대응물** — 이 검증기는 `tools/channel_lint.py`의 항목을 `verifies` 한다. 끝은 그 파일의 모듈 항목(`module.md`)이다. writer 검사의 도구인 `tools/validate.py`는 검증기 `chunk-bound-to-project-odd`가 이미 `verifies` 한다.
