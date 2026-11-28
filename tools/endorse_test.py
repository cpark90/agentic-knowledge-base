#!/usr/bin/env python3
"""인수 도구의 동작 시험 — `verified` 누적의 세 경우와 `by` 정확 비교를 본다 (유저 답 Q206-a).

늦은 `at` 은 덧붙이고, 같은 `by`·`at` 은 건너뛰며, 같은 `by` 의 가장 늦은 항목보다 이른 `at` 은 `FAIL` 로 거부한다.
`by` 가 접두어만 같은 항목(`…-5` 와 `…-5x`)은 같은 `by` 로 치지 않는다. 기존 항목은 지워지거나 바뀌지 않는다.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(os.path.abspath(__file__)).parent  # resolve() 는 runfiles 링크를 원본으로 풀어 이웃 도구를 잃는다
BY = "vnv/claude-opus-5-5"
HEAD = "---\nname: x\ngenerated: {by: a/b, at: 2026-01-01T00:00:00+09:00}\n"


def run(root: Path, by: str, at: str, *files: str):
    env = dict(os.environ, BUILD_WORKSPACE_DIRECTORY=str(root))
    return subprocess.run([sys.executable, str(TOOLS / "endorse.py"), "--by", by, "--at", at, *files],
                          env=env, capture_output=True, text=True)


class EndorseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def write(self, name: str, verified: str) -> Path:
        p = self.root / name
        p.write_text(HEAD + (f"verified: [{verified}]\n" if verified else "") + "---\n본문\n", encoding="utf-8")
        return p

    def test_later_at_appends(self):
        old = f"{{by: {BY}, at: 2026-02-01T00:00:00+09:00}}"
        p = self.write("a.md", old)
        r = run(self.root, BY, "2026-03-01T00:00:00+09:00", "a.md")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"verified: [{old}, {{by: {BY}, at: 2026-03-01T00:00:00+09:00}}]", p.read_text(encoding="utf-8"))

    def test_same_at_skips(self):
        old = f"{{by: {BY}, at: 2026-02-01T00:00:00+09:00}}"
        p = self.write("a.md", old)
        before = p.read_text(encoding="utf-8")
        r = run(self.root, BY, "2026-02-01T00:00:00+09:00", "a.md")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("건너뜀", r.stdout)
        self.assertEqual(p.read_text(encoding="utf-8"), before)

    def test_earlier_at_fails_but_others_proceed(self):
        old = f"{{by: {BY}, at: 2026-02-01T00:00:00+09:00}}"
        p = self.write("a.md", old)
        q = self.write("b.md", "")
        before = p.read_text(encoding="utf-8")
        r = run(self.root, BY, "2026-01-15T00:00:00+09:00", "a.md", "b.md")
        self.assertEqual(r.returncode, 1)
        self.assertIn("FAIL [endorse]", r.stderr)
        self.assertEqual(p.read_text(encoding="utf-8"), before)
        self.assertIn(f"verified: [{{by: {BY}, at: 2026-01-15T00:00:00+09:00}}]", q.read_text(encoding="utf-8"))

    def test_by_compared_exactly(self):
        old = f"{{by: {BY}x, at: 2026-02-01T00:00:00+09:00}}"
        p = self.write("a.md", old)
        r = run(self.root, BY, "2026-01-01T00:00:00+09:00", "a.md")
        self.assertEqual(r.returncode, 0, r.stderr)
        text = p.read_text(encoding="utf-8")
        self.assertIn(old, text)
        self.assertIn(f"{{by: {BY}, at: 2026-01-01T00:00:00+09:00}}", text)


if __name__ == "__main__":
    unittest.main()
