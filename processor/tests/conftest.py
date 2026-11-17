import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "processor"))

import odl  # noqa: E402

EXAMPLES = sorted((ROOT / "examples").glob("*.odl"))


def example(prefix):
    for p in EXAMPLES:
        if p.name.startswith(prefix):
            return p.read_text(encoding="utf-8")
    raise FileNotFoundError(prefix)


def resolve_example(prefix, **params):
    return odl.resolve(example(prefix), params or None)


def design(body, pre=""):
    """Resolve a design body wrapped in a file."""
    return odl.resolve(f"odl 0.3\n{pre}\ndesign d {{\n{body}\n}}\n")


def codes(result):
    return [d["code"] for d in result["diagnostics"]]


def errors(result):
    return [d["code"] for d in result["diagnostics"] if d["severity"] == "error"]


def panel(result, name, piece=None):
    for p in result["pieces"]:
        if piece and p["name"] != piece:
            continue
        for pan in p["panels"]:
            if pan["name"] == name:
                return pan
    raise KeyError(name)


def hinge(result, name):
    for p in result["pieces"]:
        for h in p["hinges"]:
            if h["name"] == name:
                return h
    raise KeyError(name)


def line(result, name):
    for p in result["pieces"]:
        for ln in p["lines"]:
            if ln["name"] == name:
                return ln
    raise KeyError(name)


def bbox(segs):
    """Bounding box of segments; exact for lines and for arcs."""
    import math
    xs, ys = [], []
    for s in segs:
        xs += [s["from"][0], s["to"][0]]
        ys += [s["from"][1], s["to"][1]]
        if s["type"] == "arc":
            c = s["center"]
            r = math.hypot(s["from"][0] - c[0], s["from"][1] - c[1])
            a0 = math.atan2(s["from"][1] - c[1], s["from"][0] - c[0])
            a1 = math.atan2(s["to"][1] - c[1], s["to"][0] - c[0])
            sweep = ((a1 - a0) if s["ccw"] else (a0 - a1)) % (2 * math.pi)
            for k in range(4):
                a = k * math.pi / 2
                d = ((a - a0) if s["ccw"] else (a0 - a)) % (2 * math.pi)
                if d < sweep:
                    xs.append(c[0] + r * math.cos(a))
                    ys.append(c[1] + r * math.sin(a))
        elif s["type"] == "bezier":
            xs += [s["c1"][0], s["c2"][0]]
            ys += [s["c1"][1], s["c2"][1]]
    return [min(xs), min(ys), max(xs), max(ys)]


def approx(a, b, tol=2e-3):
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(approx(x, y, tol) for x, y in zip(a, b))
    return abs(a - b) <= tol


@pytest.fixture(scope="session")
def schema():
    return json.loads((ROOT / "schema" / "odl-resolved.schema.json").read_text(encoding="utf-8"))
