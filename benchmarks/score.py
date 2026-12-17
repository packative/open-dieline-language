"""Strict flat geometry evaluator. Never execute model code."""

import ast
import csv
import io
import json
import math
import re
import sys
from collections import Counter
from statistics import mean

import ezdxf
import odl_lang
import tiktoken
from defusedxml import ElementTree
from svgpathtools import Line, parse_path

from tasks import FORMATS, cases, edges, sources, target


def rectangles(text):
    names = {}
    boxes = []

    def value(node):
        if isinstance(node, ast.Name):
            return names[node.id]
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -value(node.operand)
        raise ValueError("unsupported coordinate")

    for stmt in ast.parse(text).body:
        if (
            isinstance(stmt, ast.Assign)
            and len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name)
        ):
            names[stmt.targets[0].id] = value(stmt.value)
        elif (
            isinstance(stmt, ast.Expr)
            and isinstance(stmt.value, ast.Call)
            and isinstance(stmt.value.func, ast.Name)
            and stmt.value.func.id == "rect"
            and not stmt.value.keywords
            and len(stmt.value.args) == 4
        ):
            box = tuple(map(value, stmt.value.args))
            if min(box[2:]) <= 0:
                raise ValueError("invalid panel")
            boxes.append(box)
        else:
            raise ValueError("unsupported Python statement")
    if not boxes:
        raise ValueError("no rectangles")
    return edges(boxes)


def lines(fmt, text):
    if fmt == "python":
        return rectangles(text)
    result = []
    if fmt == "svg":
        root = ElementTree.fromstring(text)
        if root.tag != "{http://www.w3.org/2000/svg}svg" or "transform" in root.attrib:
            raise ValueError("unsupported SVG")
        x, y, width, height = map(float, root.attrib["viewBox"].split())
        for path in root:
            if path.tag != "{http://www.w3.org/2000/svg}path" or "transform" in path.attrib:
                raise ValueError("unsupported path")
            for s in parse_path(path.attrib["d"]):
                if not isinstance(s, Line):
                    raise TypeError("expected straight line")
                for p in (s.start, s.end):
                    if not (x <= p.real <= x + width and y <= p.imag <= y + height):
                        raise ValueError("clipped geometry")
                result.append((path.attrib["id"], s.start.real, -s.start.imag, s.end.real, -s.end.imag))
    else:
        if fmt == "odl":
            r = odl_lang.resolve(text, files={})
            if not r["valid"]:
                raise ValueError("invalid source")
            text = odl_lang.to_dxf(r, annotations=False)
        if not text.rstrip().endswith("EOF"):
            raise ValueError("missing EOF")
        for entity in ezdxf.read(io.StringIO(text)).modelspace():
            if entity.dxftype() != "LINE":
                raise ValueError("expected LINE")
            a, b = entity.dxf.start, entity.dxf.end
            if a.z or b.z:
                raise ValueError("non-planar line")
            result.append((entity.dxf.layer, a.x, a.y, b.x, b.y))
    if not result:
        raise ValueError("empty drawing")
    return result


def normalized(items):
    def point(x, y):
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError("non-finite point")
        return round(x, 3), round(y, 3)

    return Counter((k, *sorted((point(x, y), point(u, v)))) for k, x, y, u, v in items)


def grade(fmt, answer, args):
    blocks = re.findall(r"```[^\n]*\n(.*?)```", answer, re.DOTALL)
    text = blocks[0] if len(blocks) == 1 else answer
    try:
        actual = normalized(lines(fmt, text.strip() + "\n"))
    except Exception as exc:  # noqa: BLE001 - record parser errors on model outputs
        return "invalid:" + type(exc).__name__
    return "correct" if actual == normalized(target(*args)) else "wrong geometry"


def reference():
    enc = tiktoken.get_encoding("o200k_base")
    totals = Counter()
    for name, (l, w, h, sides) in cases():
        args = (l + 10, w, h, sides)
        for fmt, text in sources(*args).items():
            if grade(fmt, text, args) != "correct":
                raise ValueError((name, fmt))
            totals[fmt] += len(enc.encode_ordinary(text))
    print("100 reference edits per format", dict(totals))


def evaluate(paths):
    corpus = dict(cases())
    attempts = {}
    for index, path in enumerate(paths):
        seen = set()
        with open(path) as f:
            for line in f:
                r = json.loads(line)
                key = (r["id"], r["format"])
                if key in seen or key[1] not in FORMATS:
                    raise ValueError(key)
                seen.add(key)
                l, w, h, sides = corpus[key[0]]
                r["grade"] = grade(key[1], r["answer"], (l + 10, w, h, sides))
                if index and key not in attempts:
                    raise ValueError("orphan retry")
                history = attempts.setdefault(key, [])
                if not history or history[-1]["grade"] != "correct":
                    history.append(r)
    ids = {key[0] for key in attempts}
    if not ids or len(attempts) != len(ids) * len(FORMATS):
        raise ValueError("incomplete matrix")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["id", "format", "attempt", "grade", "input", "output", "seconds"])
    for key, history in attempts.items():
        for i, r in enumerate(history, 1):
            writer.writerow([*key, i, r["grade"], r["input"], r["output"], r["seconds"]])
    for fmt in FORMATS:
        histories = [attempts[name, fmt] for name in sorted(ids)]
        runs = [r for history in histories for r in history]
        wins = sum(h[-1]["grade"] == "correct" for h in histories)
        tokens = sum(r["input"] + r["output"] for r in runs)
        print(
            fmt,
            "first",
            sum(h[0]["grade"] == "correct" for h in histories),
            "final",
            wins,
            "of",
            len(ids),
            "tokens",
            tokens,
            "tokens/pass",
            round(tokens / wins, 1) if wins else "undefined",
            "mean seconds/task",
            round(mean(sum(r["seconds"] for r in h) for h in histories), 2),
            file=sys.stderr,
        )


if __name__ == "__main__":
    if len(sys.argv) == 1:
        reference()
    else:
        evaluate(sys.argv[1:])
