---
id: https://agentic-knowledge-base.dev/id/chunk/5c0dd9d9-4424-4c6e-ae1d-1b8209b24286
type: artifact
level: executable
title_ko: 파일 tools/endorse.py
title: file tools/endorse.py
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/src-tools-endorse}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: process:extract, at: 2026-10-31T18:06:07Z}
layer: process
refines: [https://agentic-knowledge-base.dev/id/chunk/4ec4de00-ea81-4ed0-abf7-40beedc25e38]
---
**파일** — `tools/endorse.py` 다. 108줄이고 이 단위 지식은 추출 생성물이다. 함수와 클래스, 절은 항목으로 올리지 않고 그 원문은 소스에만 있다. 링크와 가정의 자리가 이 파일 항목이다.

**모듈 머리** — 모듈 docstring 과 import 다.

<!-- 인용 시작: 소스 파일에서 그대로 옮긴 코드 — 생성기는 원문을 고쳐 쓰지 않는다 -->
```python
#!/usr/bin/env python3
"""인수 — 쓰기 권한이 있는 역할이 검토한 단위 지식에 OKF verified 를 붙인다 (writer 검사의 해소 수단).

hci 가 만든 단위 지식(generated.by: hci/…)은 그 지식 종류를 쓸 수 있는 역할(orchestrator 등)의 verified 가 있어야 게이트를
통과한다. 이 도구는 검토를 대신하지 않는다 — 검토한 역할이 자기 이름으로 돌린다.
`--at` 이 지금보다 뒤이면 `FAIL [endorse]` 로 거부한다 — 미래 시각의 도장은 검토보다 앞선 인수를 꾸밀 수 있고, 게이트는
시계에 의존할 수 없어(재현성) 이 판정은 쓰는 시점에만 할 수 있다.
`verified` 는 누적한다(Q159-a, Q206-a). 같은 `by` 의 항목을 파싱해 `by` 값을 정확히 비교하고 `at` 으로 셋 중 하나를 고른다.
`at` 이 그 `by` 의 가장 늦은 항목보다 늦으면 끝에 덧붙인다. `by` 와 `at` 이 모두 같은 항목이 있으면 건너뛴다(멱등).
가장 늦은 항목보다 이르면 `FAIL [endorse]` 로 거부한다 — 늦은 검증 뒤에 이른 검증을 적으면 이력의 순서를 거스른다.
한 파일이 거부돼도 나머지는 처리하고 종료 코드만 FAIL 이다. 기존 항목은 지우거나 고치지 않는다.
사용: bazel run //tools:endorse -- --by orchestrator/claude-fable-5 --at 2026-09-11T10:00:00+09:00 <단위 지식 파일...>
"""
import argparse
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

try:  # 종료 코드 규약의 단일 정의 위치는 kb_lib 다
    from tools import kb_lib
except ImportError:
    import kb_lib
```
<!-- 인용 끝 -->
