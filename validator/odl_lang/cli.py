"""Command line (or ``python -m odl_lang``):

    odl-lang check FILE...                       syntax check
    odl-lang resolve FILE [-p L=120mm] [-o out.json]   the resolved dieline as JSON
    odl-lang dxf FILE [-p L=120mm] [-o out.dxf]        the dieline as DXF
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import VERSION, check, directory_files, grammar_path, reserved_words, resolve, to_dxf


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="odl-lang", description=f"Syntax checker and reference processor for ODL {VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check the syntax of ODL files")
    p_check.add_argument("files", nargs="+")
    p_check.add_argument("--json", action="store_true", help="print the findings as JSON")
    for name, text in (("resolve", "evaluate a design and print its resolved dieline as JSON"),
                       ("dxf", "evaluate a design and write it as DXF")):
        sp = sub.add_parser(name, help=text)
        sp.add_argument("file")
        sp.add_argument("-p", "--param", action="append", default=[], metavar="NAME=VALUE",
                        help="a parameter value, e.g. L=120mm, window=false, opening=tear")
        sp.add_argument("--root", help="the directory imports may be read from (default: the file's directory)")
        sp.add_argument("-d", "--design", help="the design to evaluate, when the file has several")
        sp.add_argument("-o", "--output", help="the file to write (default: standard output)")
        if name == "dxf":
            sp.add_argument("--force", action="store_true", help="write an invalid dieline anyway (11.4)")
            sp.add_argument("--no-annotations", action="store_true", help="leave out texts and dimensions")
    sub.add_parser("grammar", help="print the path of the grammar file")
    sub.add_parser("reserved", help="print the reserved words")
    args = parser.parse_args(argv)

    if args.command == "grammar":
        print(grammar_path())
        return 0
    if args.command == "reserved":
        print(" ".join(reserved_words()))
        return 0

    if args.command in ("resolve", "dxf"):
        return _evaluate(args)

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


def _evaluate(args) -> int:
    params = {}
    for item in args.param:
        name, _, value = item.partition("=")
        params[name.strip()] = value.strip()
    file = Path(args.file).resolve()
    root = Path(args.root).resolve() if args.root else file.parent
    if root != file.parent and root not in file.parents:
        print(f"{args.file}: not inside --root {args.root}", file=sys.stderr)
        return 2
    result = resolve(file.read_text(encoding="utf-8"), params, design=args.design,
                     files=directory_files(root), path=file.relative_to(root).as_posix())
    for d in result["diagnostics"]:
        shown = os.path.relpath(root / d["file"]) if d.get("file") else args.file
        where = f"{shown}:{d['line']}:{d['column']}" if d.get("line") else shown
        msg = d["message"] if isinstance(d["message"], str) else d["message"].get("text", "")
        print(f"{where}: {d['code']} {msg}", file=sys.stderr)
    if args.command == "resolve":
        text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    else:
        if not result["valid"] and not args.force:
            print(f"{args.file}: the dieline is not valid; nothing written (use --force to write it anyway)",
                  file=sys.stderr)
            return 1
        text = to_dxf(result, annotations=not args.no_annotations)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"{args.file}: wrote {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
