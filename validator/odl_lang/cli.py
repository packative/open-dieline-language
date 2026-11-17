"""Command line: ``odl-lang check FILE...`` (or ``python -m odl_lang check FILE...``)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import VERSION, check, grammar_path, reserved_words


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="odl-lang", description=f"Syntax checker for ODL {VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check the syntax of ODL files")
    p_check.add_argument("files", nargs="+")
    p_check.add_argument("--json", action="store_true", help="print the findings as JSON")
    sub.add_parser("grammar", help="print the path of the grammar file")
    sub.add_parser("reserved", help="print the reserved words")
    args = parser.parse_args(argv)

    if args.command == "grammar":
        print(grammar_path())
        return 0
    if args.command == "reserved":
        print(" ".join(reserved_words()))
        return 0

    failed, report = 0, {}
    for name in args.files:
        problems = check(Path(name).read_text(encoding="utf-8"))
        report[name] = [p.to_dict() for p in problems]
        failed += bool(problems)
        if not args.json:
            for p in problems:
                print(p.format(name))
                if p.expected:
                    print("  expected one of: " + ", ".join(p.expected[:12]) + (" ..." if len(p.expected) > 12 else ""))
            if not problems:
                print(f"{name}: syntax ok")
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
