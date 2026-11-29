---
id: https://agentic-knowledge-base.dev/id/chunk/f27e3bb2-85d8-43e1-9020-f659f1d58743
type: artifact
level: executable
title_ko: 파일 tools/kb_lib.py
title: file tools/kb_lib.py
status: stable
sources: [{resource: https://agentic-knowledge-base.dev/id/src-tools-kb-lib}]
assumes: [https://agentic-knowledge-base.dev/id/asm-bazel-toolchain, https://agentic-knowledge-base.dev/id/asm-chunk-conventions]
generated: {by: process:extract, at: 2026-11-28T16:05:40Z}
layer: process
refines: [https://agentic-knowledge-base.dev/id/chunk/ff72735f-0f6b-4d18-b673-004825efe869, https://agentic-knowledge-base.dev/id/chunk/a53c0f16-b020-471b-8106-6ec0043ac0dd, https://agentic-knowledge-base.dev/id/chunk/120eba0b-c9d8-433e-9f52-d35502589c23]
---
**파일** — `tools/kb_lib.py` 다. 2857줄이고 이 단위 지식은 추출 생성물이다. 함수와 클래스, 절은 항목으로 올리지 않고 그 원문은 소스에만 있다. 링크와 가정의 자리가 이 파일 항목이다.

**모듈 머리** — 모듈 docstring 과 import 다.

<!-- 인용 시작: 소스 파일에서 그대로 옮긴 코드 — 생성기는 원문을 고쳐 쓰지 않는다 -->
```python
"""공용 그래프 적재·어휘 헬퍼.

접미사 규약(노트 0.2절)과 네임스페이스(0.3절, 0.7절)의 단일 정의 위치.
"""

from __future__ import annotations

import hashlib
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from rdflib import Graph, Namespace, RDF, RDFS, OWL, URIRef
from rdflib.namespace import SKOS

# 본문을 떼는 규칙과 토큰 계수기의 단일 정의 위치는 `chunk2kg` 다 — head 액션은 타깃마다 돌고 rdflib 를 싣지 않으므로
# (`py_binary //tools:chunk2kg` 의 deps 가 비어 있다) 계수기가 이 모듈에 있으면 액션마다 rdflib 적재를 문다.
# 여기서는 이름만 다시 내보낸다: 쓰는 자리는 `kb_lib.body_text`·`kb_lib.token_count` 하나다 (STYLEGUIDE §7 단일 정의 위치).
try:  # PLANES·LEVELS·STATES 리터럴 읽기 함수의 단일 정의 위치도 chunk2kg 하나다(오케스트레이터 판정, 2026-09-27) —
    from tools.chunk2kg import load_plane_level_state  # bazel runfiles: 워크스페이스 루트가 sys.path 에 있다
    from tools.chunk2kg import BODY_SLOT_MARKERS  # 본문 슬롯 표지 낱말의 단일 정의 위치 — 겹침 검사(아래)의 입력
    from tools.chunk2kg import BODY_SLOT_SPAN, body_slot_mark  # 표지 판정의 단일 정의 위치 — 방출·decision-role·consistency 가 쓴다
    from tools.chunk2kg import NORM_HEAD_KEYS, NORM_SECTION_KEYS, plane_of_class
    from tools.chunk2kg import ID_BASE, ID_BASE_DEFAULT, ID_BASE_ENV, runfiles_repo_dirs  # noqa: F401 — `id:` 이름공간의 단일 정의 위치 (task 0327 손질 9)
    from tools.chunk2kg import (TOKENIZER_NAME, TOKENIZER_PACKAGE, TOKENIZER_PACKAGE_VERSION,  # noqa: F401
                                TOKENIZER_VOCAB_ENV, TOKENIZER_VOCAB_FILE, TOKENIZER_VOCAB_REPO,
                                TOKENIZER_VOCAB_SHA256, body_text, load_tokenizer, token_count,
                                tokenizer_vocab_fingerprint, tokenizer_vocab_path)
except ImportError:
    from chunk2kg import load_plane_level_state  # 직접 실행: 스크립트 디렉토리 기준 (chunk2kg.py 가 같은 srcs 에 있어야 한다)
    from chunk2kg import BODY_SLOT_MARKERS
    from chunk2kg import BODY_SLOT_SPAN, body_slot_mark
    from chunk2kg import NORM_HEAD_KEYS, NORM_SECTION_KEYS, plane_of_class
    from chunk2kg import ID_BASE, ID_BASE_DEFAULT, ID_BASE_ENV, runfiles_repo_dirs  # noqa: F401 — `id:` 이름공간의 단일 정의 위치 (task 0327 손질 9)
    from chunk2kg import (TOKENIZER_NAME, TOKENIZER_PACKAGE, TOKENIZER_PACKAGE_VERSION,  # noqa: F401
                          TOKENIZER_VOCAB_ENV, TOKENIZER_VOCAB_FILE, TOKENIZER_VOCAB_REPO,
                          TOKENIZER_VOCAB_SHA256, body_text, load_tokenizer, token_count,
                          tokenizer_vocab_fingerprint, tokenizer_vocab_path)
```
<!-- 인용 끝 -->
