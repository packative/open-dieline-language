"""The solved profile (11.5): written, parsed by the grammar, and resolved to the same geometry."""
import math
import re

import pytest

import odl
from conftest import EXAMPLES, design, example
from odl.parse import parse

TOL = 2e-3          # two steps of the drawing precision


def seg_key(s):
    return (s["type"], s.get("ccw"))


def same_segments(a, b, names=True):
    assert len(a) == len(b)
    for x, y in zip(a, b):
        assert seg_key(x) == seg_key(y)
        for k in ("from", "to", "c1", "c2"):
            if k in x:
                assert math.hypot(x[k][0] - y[k][0], x[k][1] - y[k][1]) <= TOL, (k, x, y)
        if x["type"] == "arc":           # the centre is derived from the rounded end points and the bulge
            assert math.hypot(x["center"][0] - y["center"][0], x["center"][1] - y["center"][1]) <= 5 * TOL, (x, y)
        assert x.get("kind") == y.get("kind")


def same_geometry(a, b):
    assert [p["name"] for p in a["pieces"]] == [p["name"] for p in b["pieces"]]
    for pa, pb in zip(a["pieces"], b["pieces"]):
        for u, v in zip(pa["bbox"], pb["bbox"]):
            assert abs(u - v) <= TOL
        assert pa.get("material") == pb.get("material")
        assert (pa["count"], pa["grain_axis"]) == (pb["count"], pb["grain_axis"])
        assert [x["name"] for x in pa["panels"]] == [x["name"] for x in pb["panels"]]
        for x, y in zip(pa["panels"], pb["panels"]):
            assert x.get("role") == y.get("role")
            same_segments(x["outline"], y["outline"])
            assert len(x.get("holes", [])) == len(y.get("holes", []))
            perimeter = sum(math.hypot(s["to"][0] - s["from"][0], s["to"][1] - s["from"][1]) for s in x["outline"])
            assert abs(x["area"] - y["area"]) <= 1e-3 * (perimeter + 1)
        assert [x["name"] for x in pa["hinges"]] == [x["name"] for x in pb["hinges"]]
        for x, y in zip(pa["hinges"], pb["hinges"]):
            assert x["panels"] == y["panels"] and x["kind"] == y["kind"] and x.get("angle") == y.get("angle")
            same_segments(x["segments"], y["segments"])
        assert [x["name"] for x in pa["lines"]] == [x["name"] for x in pb["lines"]]
        for x, y in zip(pa["lines"], pb["lines"]):
            assert x["kind"] == y["kind"] and x["closed"] == y["closed"] and x.get("panel") == y.get("panel")
            same_segments(x["segments"], y["segments"])
        assert pa["nicks"] == pb["nicks"] and pa["texts"] == pb["texts"] and pa["dimensions"] == pb["dimensions"]
    assert a["materials"] == b["materials"] and a["process"] == b["process"]
    assert a["design"].get("meta") == b["design"].get("meta") and a["design"]["drawing"] == b["design"]["drawing"]


def same_foldings(a, b):
    fa = [f for f in a["foldings"] if f["name"] != "default"]
    fb = [f for f in b["foldings"] if f["name"] != "default"]
    assert len(fa) == len(fb)
    for x, y in zip(fa, fb):
        assert x["bases"] == y["bases"] and x["steps"] == y["steps"] and x["fits"] == y["fits"]
        assert x.get("title") == y.get("title") and abs(x["tolerance"] - y["tolerance"]) < 1e-9
        assert [(j["name"], j["type"], j["form"], j["operands"], j["after_step"], j.get("verified"))
                for j in x["joins"]] == \
               [(j["name"], j["type"], j["form"], j["operands"], j["after_step"], j.get("verified"))
                for j in y["joins"]]


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_round_trip(path):
    first = odl.resolve(path.read_text(encoding="utf-8"))
    text = odl.to_solved(first)
    parse(text)                                    # the solved profile is ODL
    second = odl.resolve(text)
    assert second["valid"], second["diagnostics"]
    same_geometry(first, second)
    same_foldings(first, second)
    # the canonical text is stable; a bulge is derived from rounded points and may move in its last digits
    blur = lambda t: re.sub(r"bulge (-?\d+\.\d{4})\d*", r"bulge \1", t)   # noqa: E731
    assert blur(odl.to_solved(second)) == blur(text)


def test_round_trip_with_options():
    for prefix, params in (("02", {"opening": "tear", "vents": 4}), ("06", {"grade": "b_flute", "tab_width": 45}),
                           ("00", {"L": 133.337, "W": 17.2}), ("05", {"sag": 17.5, "W": 81.3})):
        first = odl.resolve(example(prefix), params)
        assert first["valid"], first["diagnostics"]
        second = odl.resolve(odl.to_solved(first))
        assert second["valid"], second["diagnostics"]
        same_geometry(first, second)
        same_foldings(first, second)


def test_solved_profile_is_level_0():
    text = odl.to_solved(odl.resolve(example("02")))
    starts = {ln.split()[0] for ln in text.splitlines() if ln.strip()}
    assert starts <= {"odl", "design", "meta", "drawing", "material", "process", "piece", "grain_axis:", "panel",
                      "hinge", "draw", "nick", "folding", "base:", "tolerance:", "step", "duration:", "fold", "join",
                      "}"}
    assert " on " not in text and "extend(" not in text
    assert "panel top.lid: closure = path {" in text
    assert "hinge top.tuck: top.lid ~ top.tuck as crease(side: outside)" in text
    assert "fold top.lid to 90deg" in text and "join tuck top_lock: top.tuck.outside to front.inside" in text
    assert "piece blank of board {" in text
    # coordinates are plain numbers without trailing zeros; outlines start at the lowest, then leftmost vertex
    assert "panel front: wall = path { move (0, 0)  line to (80, 0)" in text
    assert not re.search(r"\d(mm|cm|in|pt)\b", text)


def test_solved_profile_keeps_names_attributes_and_untooled_parts():
    first = design("""
        meta { standard: "X 1"  tags: ["a", "b"]  x_tool: draft }
        panel a = rect(50mm, 40mm) { x_note: "main" }
        panel b = extend(20mm) on a.right { relief: 5mm, angle: 45deg }
        for i in 0..1 { panel tab[i] = extend(4mm) on a.top from 10mm + i * 20mm to 20mm + i * 20mm as score }
        text t in b = "A \\"quoted\\" note" [ko: "메모"] at b.center rotate 90deg
        draw x_wave(action: partial, tool: "W1") w in a = path { move (5, 5) curve to (45, 5) via (15, 15), (35, -5) }
        nick a.bottom @ 50% { width: 0.4mm }
    """)
    assert first["valid"], first["diagnostics"]
    text = odl.to_solved(first)
    assert "hinge b: a ~ b along path { move (50, 5)  line to (50, 35) } as crease(side: outside) { angle: 45 }" in text
    assert "panel tab[1] = path {" in text and 'x_note: "main"' in text and "x_tool: \"draft\"" in text
    second = odl.resolve(text)
    assert second["valid"], second["diagnostics"]
    same_geometry(first, second)
    assert second["pieces"][0]["texts"][0]["string"] == {"text": 'A "quoted" note', "translations": {"ko": "메모"}}
    assert second["foldings"][0]["steps"][0]["folds"][0] == {"hinge": "b", "angle": 45, "source": "default"}
