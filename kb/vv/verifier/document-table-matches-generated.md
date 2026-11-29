---
id: https://agentic-knowledge-base.dev/id/chunk/81ed75cb-35eb-454f-9532-a474f0a9ffe8
type: artifact
level: executable
title_ko: 진입점 문서 셋이 적은 수치와 생성물의 같은 이름 수치가 짝마다 같아 doccheck --report 의 어긋난 쌍이 0 이다
title: Every number the entry-point documents write equals the same-named generated number, so doccheck --report shows zero mismatched pairs
status: draft
sources: [{resource: https://agentic-knowledge-base.dev/id/doc-vv-profile-hazards}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
refines: [https://agentic-knowledge-base.dev/id/chunk/b173e680-0135-4d83-9e0f-d8fb77d77407]
generated: {by: vnv/claude-sonnet-5-5, at: 2026-11-29T12:13:52+09:00}
layer: process
verifies: [https://agentic-knowledge-base.dev/id/chunk/b0a0581f-f939-44a3-9cb5-e4ab7398ab94]
---
**검증기** — 기준 `document-table-matches-generated`의 양성 판정을 `doccheck`의 보고 모드로 잰다. 표본은 진입점 문서 셋(`docs/rules.md`·`docs/method.md`·`docs/tools.md`)과 실행 시점의 생성물 `//kg:metrics`·`//kg:audit`·`//kg:link_candidates`다.

**자극** — 생성물을 먼저 빌드하고 `--report`가 문서가 적은 수치를 같은 이름의 생성물 수치와 짝지어 대조한다. 입력은 저장소의 문서와 그래프 그대로이고 임시 문서는 없다.

**기대** — 두 실행 모두 종료 0이고, 보고 줄에 문구 `어긋난 쌍 0`이 있다. 어긋난 쌍이 있으면 같은 종료 0으로 `어긋남` 줄이 나오므로 판정은 이 문구의 유무다.

```yaml
expect:
  - exit: 0
  - exit: 0
    contains:
      - "어긋난 쌍 0"
```

**실행 명령** — `bazel build //kg:metrics //kg:audit //kg:link_candidates; python3 tools/doccheck.py --report --root . --waivers docs/waivers.md`

**등급과 판정 범위** — 등급은 B다. `--report`는 설계상 상시 종료 0인 보고 모드라 `bazel test //...`의 게이트가 아니고, 등급 A는 사람 해석 없는 게이트 판정을 요구한다. 이름의 짝짓기 대상은 문서 셋과 기준이 정한 이름 열로 닫혀 있고, 그 밖의 문서와 수치는 판정 밖이다. 음성 쪽은 테스트 케이스 `document-table-number-mismatch-factor-1`이 맡는다.

**검증 대응물** — 이 검증기는 `tools/doccheck.py`의 항목을 `verifies` 한다. 끝은 그 파일의 모듈 항목(`module.md`)이다.
