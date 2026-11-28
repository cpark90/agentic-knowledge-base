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

TAG = kb_lib.ENDORSE_TAG  # 도구 태그 — 게이트가 아니다 (defs/kb.bzl 의 TOOL_TAGS)


def future_at(at: str) -> str:
    """`--at` 이 읽히지 않거나 지금보다 뒤이면 거부 사유를, 아니면 빈 문자열을 낸다. 시간대가 없으면 지역 시각으로 읽는다."""
    try:
        when = datetime.fromisoformat(at.strip().replace("Z", "+00:00"))
    except ValueError:
        return f"--at {at!r} 이 ISO 8601 이 아니다"
    when = when.astimezone() if when.tzinfo is None else when
    now = datetime.now(timezone.utc)
    if when > now:
        return f"--at {at} 이 지금({now.isoformat(timespec='seconds')})보다 뒤다 — 도장 시각은 `date -Iseconds` 측정치를 쓴다"
    return ""


ENTRY = re.compile(r"\{by: ([^,}]+?), at: ([^}]+?)\}")


def parse_at(at: str):
    """ISO 8601 시각을 시간대가 있는 값으로 읽는다. 읽히지 않으면 None 이다. 시간대가 없으면 지역 시각으로 읽는다."""
    try:
        when = datetime.fromisoformat(at.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return when.astimezone() if when.tzinfo is None else when


def classify(existing: str, by: str, at: str) -> str:
    """기존 `verified` 목록 본문에 대해 새 항목의 처리를 `append`·`skip`·`older` 로 가른다. `by` 는 정확히 비교한다."""
    new = parse_at(at)
    latest = None
    for b, t in ENTRY.findall(existing):
        if b.strip() != by:
            continue
        old = parse_at(t)
        if t.strip() == at.strip() or (old is not None and new is not None and old == new):
            return "skip"
        if old is not None and (latest is None or old > latest):
            latest = old
    if latest is not None and new is not None and new < latest:
        return "older"
    return "append"


# ── 검토한 단위 지식에 verified 를 붙인다 ────────────────────

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--by", required=True, help="<역할>/<모델> — 카탈로그에 있는, 그 지식 종류를 쓰는 역할")
    ap.add_argument("--at", required=True, help="ISO 8601")
    ap.add_argument("files", nargs="+")
    a = ap.parse_args()
    reason = future_at(a.at)
    if reason:
        print(f"FAIL [{TAG}] {reason}", file=sys.stderr)
        return kb_lib.EXIT_FAIL
    root = Path(os.environ.get("BUILD_WORKSPACE_DIRECTORY", "."))
    rc = 0
    for f in a.files:
        p = root / f
        t = p.read_text(encoding="utf-8")
        entry = f"{{by: {a.by}, at: {a.at}}}"
        m = re.search(r"^verified: \[(.*)\]$", t, re.M)
        if m:
            kind = classify(m.group(1), a.by, a.at)
            if kind == "skip":
                print(f"{f}: 건너뜀 — {a.by} 의 {a.at} 항목이 이미 있다")
                continue
            if kind == "older":
                print(f"FAIL [{TAG}] {f}: {a.by} 의 기존 항목보다 이른 --at {a.at} 은 이력의 순서를 거스른다", file=sys.stderr)
                rc = kb_lib.EXIT_FAIL
                continue
            t = t.replace(m.group(0), f"verified: [{m.group(1)}, {entry}]")
        else:
            t = re.sub(r"^(generated: .*)$", r"\1\nverified: [" + entry + "]", t, count=1, flags=re.M)
        p.write_text(t, encoding="utf-8")
        print(f"{f}: verified by {a.by}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
