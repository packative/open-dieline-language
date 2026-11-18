#!/usr/bin/env python3
"""Keep the grammar, the examples and the specification in step.

- every file in examples/ must parse;
- every file in tests/invalid/ must be rejected;
- every ```odl block in docs/ and README.md must parse, as a file or as a fragment
  (blocks that only include a file with a snippet line are skipped: the file is checked).

Usage: python tools/check.py      (exit code 0 when everything behaves as expected)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "validator"))

import odl_lang  # noqa: E402  (the syntax checker of this repository)

ROOT = Path(__file__).resolve().parent.parent
FENCE = re.compile(r"```odl\n(.*?)```", re.S)

# A fragment in the specification is tried as a whole file, then inside each wrapper.
WRAPPERS = (
    "{}",
    "odl 0.4\n{}",
    "odl 0.4\ndesign _ {{\n{}\n}}",
    "odl 0.4\ndesign _ {{ folding _ {{\n{}\n}} }}",
)


def parses(text: str):
    """None when the text is valid ODL syntax, else the first problem."""
    problems = odl_lang.check(text)
    return problems[0].format() if problems else None


def main() -> int:
    failed = 0

    for path in sorted((ROOT / "examples").glob("*.odl")):
        err = parses(path.read_text(encoding="utf-8"))
        failed += err is not None
        print(f"{'FAIL    ' if err else 'ok      '} {path.relative_to(ROOT)}" + (f"\n{err}" if err else ""))

    for path in sorted((ROOT / "tests" / "invalid").glob("*.odl")):
        err = parses(path.read_text(encoding="utf-8"))
        failed += err is None
        print(f"{'rejected' if err else 'FAIL    '} {path.relative_to(ROOT)}"
              + ("" if err else " (accepted, must be rejected)"))

    docs = sorted((ROOT / "docs").rglob("*.md")) + [ROOT / "README.md"]
    for path in docs:
        blocks = [b for b in FENCE.findall(path.read_text(encoding="utf-8")) if "--8<--" not in b]
        bad = []
        for number, block in enumerate(blocks, 1):
            errors = [parses(w.format(block)) for w in WRAPPERS]
            if all(errors):
                bad.append((number, errors[-2]))
        failed += len(bad)
        print(f"{'FAIL    ' if bad else 'ok      '} {path.relative_to(ROOT)} ({len(blocks)} blocks)")
        for number, err in bad:
            print(f"  block {number}: {err}")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
