"""Command line: `python -m odl resolve FILE.odl` and `python -m odl check FILE.odl`."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .diagnostics import Diagnostic
from .resolve import resolve
from .solved import to_solved
from .svg import to_svg


def _print_diags(result, file, stream):
    for d in result.get("diagnostics", []):
        stream.write(f"{d.get('file') or file}:{d.get('line', 0)}:{d.get('column', 0)}: {d['code']} {d['message']}\n")
        vals = d.get("values") or {}
        if "left" in vals and "right" in vals:
            stream.write(f"  left side: {vals['left']}\n  right side: {vals['right']}\n")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="odl", description="Reference processor for ODL 0.3 (draft).")
    sub = ap.add_subparsers(dest="command", required=True)
    for name in ("resolve", "check"):
        sp = sub.add_parser(name)
        sp.add_argument("file")
        sp.add_argument("--set", action="append", default=[], metavar="NAME=VALUE",
                        help="override a parameter, e.g. --set L=120mm")
        sp.add_argument("--design", help="name of the design to evaluate (default: the first)")
        if name == "resolve":
            sp.add_argument("--json", metavar="OUT", help="write the resolved dieline as JSON ('-' for stdout)")
            sp.add_argument("--svg", metavar="OUT", help="write a flat drawing as SVG")
            sp.add_argument("--solved", metavar="OUT", help="write the solved profile as ODL")
    args = ap.parse_args(argv)
    params = {}
    for item in args.set:
        if "=" not in item:
            ap.error(f"--set needs NAME=VALUE, got {item!r}")
        key, value = item.split("=", 1)
        params[key.strip()] = value.strip()
    path = Path(args.file)
    try:
        source = path.read_text(encoding="utf-8")
    except OSError as exc:
        sys.stderr.write(f"{args.file}: {exc.strerror}\n")
        return 2
    result = resolve(source, params, args.design, str(path.parent), filename=args.file)
    _print_diags(result, args.file, sys.stderr if args.command == "resolve" else sys.stdout)
    if args.command == "check":
        print(f"{args.file}: {'valid' if result['valid'] else 'not valid'}")
        return 0 if result["valid"] else 1
    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.json == "-" or not (args.json or args.svg or args.solved):
        sys.stdout.write(text)
    elif args.json:
        Path(args.json).write_text(text, encoding="utf-8")
    if args.svg:
        Path(args.svg).write_text(to_svg(result), encoding="utf-8")
    if args.solved:
        Path(args.solved).write_text(to_solved(result), encoding="utf-8")
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
