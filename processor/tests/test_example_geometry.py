"""Hand-computed expectations for the examples."""
import math

import odl
from conftest import approx, bbox, example, hinge, line, panel, resolve_example

TAN10 = math.tan(math.radians(10))


def box(result, name):
    return bbox(panel(result, name)["outline"])


# ---- 00 sleeve -------------------------------------------------------------------

def test_sleeve_panels():
    r = resolve_example("00")
    assert approx(box(r, "front"), [0, 0, 90, 60])
    assert approx(box(r, "right"), [90, 0, 120, 60])
    assert approx(box(r, "back"), [120, 0, 210, 60])
    assert approx(box(r, "left"), [210, 0, 239.6, 60])
    assert approx(r["pieces"][0]["bbox"], [-12, 0, 239.6, 60])
    assert r["pieces"][0]["material"] == "board"


def test_sleeve_glue_flap_tapers():
    r = resolve_example("00")
    pts = sorted((s["from"][0], s["from"][1]) for s in panel(r, "glue_flap")["outline"])
    d = 12 * TAN10
    assert approx([list(p) for p in pts], [[-12, d], [-12, 60 - d], [0, 0], [0, 60]])
    names = {s.get("name") for s in panel(r, "glue_flap")["outline"]}
    assert names == {"base", "outer", "side_a", "side_b"}
    # side_a is at the start of the hinge: its lower end on a vertical edge
    side_a = [s for s in panel(r, "glue_flap")["outline"] if s.get("name") == "side_a"][0]
    assert max(side_a["from"][1], side_a["to"][1]) < 5


def test_sleeve_hinges():
    r = resolve_example("00")
    want = {"right": 90, "back": 120, "left": 210, "glue_flap": 0}
    for name, x in want.items():
        h = hinge(r, name)
        assert h["kind"]["name"] == "crease" and h["kind"]["args"]["side"] == "outside"
        (s,) = h["segments"]
        assert approx(s["from"], [x, 0]) and approx(s["to"], [x, 60])      # bottom to top
    assert hinge(r, "glue_flap")["panels"] == ["front", "glue_flap"]
    # a hinge is not repeated as tooling in the outlines it lies on
    on_hinge = [s for s in panel(r, "front")["outline"] if "kind" not in s]
    assert len(on_hinge) == 2 and all(s["from"][0] == s["to"][0] for s in on_hinge)
    assert all(s["kind"]["name"] == "cut" for s in panel(r, "front")["outline"] if "kind" in s)


def test_sleeve_window_and_tear_line():
    r = resolve_example("00")
    front = panel(r, "front")
    assert len(front["holes"]) == 1
    assert approx(bbox(front["holes"][0]), [22.5, 15, 67.5, 45])
    window = line(r, "window")
    assert window["closed"] and window["panel"] == "front" and window["kind"]["name"] == "cut"
    assert sum(1 for s in window["segments"] if s["type"] == "arc") == 4
    area = 90 * 60 - (45 * 30 - (4 - math.pi) * 16)
    assert abs(front["area"] - area) < 1e-3
    tear = line(r, "tear_line")
    assert tear["kind"] == {"name": "perf", "args": {"cut": 3.0, "tie": 1.0, "pattern": "straight"}, "class": "tooling"}
    assert approx(tear["segments"][0]["from"], [165, 0]) and approx(tear["segments"][0]["to"], [165, 60])
    assert tear["closed"] is False and tear["panel"] == "back"


def test_sleeve_folding():
    r = resolve_example("00")
    (f,) = r["foldings"]
    assert f["bases"] == ["front"] and abs(f["tolerance"] - 0.6) < 1e-9
    assert [x["hinge"] for x in f["steps"][0]["folds"]] == ["right", "back", "left", "glue_flap"]
    assert all(x["angle"] == 90 and x["source"] == "authored" and "closing" not in x for x in f["steps"][0]["folds"])
    seam, corner = f["joins"]
    assert seam["form"] == "face" and seam["after_step"] == 1 and seam["verified"]
    assert seam["operands"] == [{"panel": "glue_flap", "face": "outside"}, {"panel": "left", "face": "inside"}]
    assert corner["form"] == "edge" and corner["operands"][0] == {"panel": "left", "edge": "right"}
    assert abs(corner["measured"]["distance"] - 0.4) < 1e-6      # the board allowance shows as a gap


def test_sleeve_override_length():
    r = odl.resolve(example("00"), {"L": 120})
    assert r["valid"] and r["design"]["parameters"]["L"]["value"] == 120
    assert approx(box(r, "front"), [0, 0, 120, 60])
    assert approx(box(r, "back"), [150, 0, 270, 60])
    assert approx(box(r, "left"), [270, 0, 299.6, 60])
    assert approx(bbox(panel(r, "front")["holes"][0]), [30, 15, 90, 45])
    assert approx(line(r, "tear_line")["segments"][0]["from"], [210, 0])
    r2 = odl.resolve(example("00"), {"L": "12cm", "W": "1in"})
    assert approx(box(r2, "right"), [120, 0, 145.4, 60])


# ---- 01 regular slotted container ---------------------------------------------------

def test_rsc_blank():
    r = resolve_example("01")
    x0, y0, x1, y1 = r["pieces"][0]["bbox"]
    assert approx(x1 - x0, 1044) and approx(y1 - y0, 359)
    out = r["design"]["outputs"]
    assert approx(out["blank_length"]["value"], 1044) and approx(out["blank_width"]["value"], 359)
    assert out["blank_length"]["label"] == "Blank length"
    assert approx(box(r, "front")[2] - box(r, "front")[0], box(r, "back")[2] - box(r, "back")[0])
    assert len(r["pieces"][0]["panels"]) == 13
    assert all(h["kind"]["name"] == "score" for h in r["pieces"][0]["hinges"])


def test_rsc_flaps_and_names():
    r = resolve_example("01")
    assert approx(box(r, "top[front]"), [3, 156, 300, 257.5])
    assert approx(box(r, "bottom[left]"), [812, -101.5, 1006, 0])
    h = hinge(r, "top[front]")
    assert h["panels"] == ["front", "top[front]"]
    assert approx(h["segments"][0]["from"], [3, 156]) and approx(h["segments"][0]["to"], [300, 156])
    # the inset parts of the wall's edge stay cut; the hinge part carries no kind
    top = [s for s in panel(r, "front")["outline"] if s["from"][1] == 156 and s["to"][1] == 156]
    assert sorted(("kind" in s, round(abs(s["from"][0] - s["to"][0]), 3)) for s in top) == \
        [(False, 297.0), (True, 3.0), (True, 3.0)]
    p = r["design"]["parameters"]["L"]
    assert p["label"] == {"text": "Inner length", "translations": {"ko": "내측 길이", "ja": "内寸長さ"}}
    assert p["role"] == "length" and p["range"] == [80, 1200]
    assert r["design"]["meta"]["standard"] == "FEFCO 0201" and r["design"]["meta"]["dimensions"] == "inner"
    assert r["materials"][0]["bend_radius"] == 3 and r["materials"][0]["grain"] == "y"
    assert r["process"]["nicks"] == "auto"


def test_rsc_folding_expands_indexed_names():
    r = resolve_example("01")
    f = r["foldings"][0]
    assert [x["hinge"] for x in f["steps"][1]["folds"]] == ["bottom[right]", "bottom[left]"]
    assert f["steps"][4]["duration"] == 1.5 and f["steps"][0]["duration"] == 1
    assert f["joins"][0]["attributes"]["adhesive"] == "PVA"


# ---- 02 tuck end carton -----------------------------------------------------------

def test_tuck_end_defaults():
    r = resolve_example("02")
    names = [p["name"] for p in r["pieces"][0]["panels"]]
    assert "top.lid" in names and "bottom.tuck" in names and "dust_tr" in names
    assert approx(box(r, "top.lid"), [120, 120, 200, 160])
    assert approx(box(r, "top.tuck"), [120.5, 160, 199.5, 174])
    assert approx(box(r, "bottom.tuck"), [120.5, -54, 199.5, -40])
    assert sum(1 for s in panel(r, "top.tuck")["outline"] if s["type"] == "arc") == 2
    assert [ln["name"] for ln in r["pieces"][0]["lines"]] == ["window_hole"]
    assert approx(bbox(panel(r, "front")["holes"][0]), [16, 30, 64, 78])
    (nick,) = r["pieces"][0]["nicks"]
    assert approx(nick["at"], [40, 0]) and nick["width"] == 0.4 and nick["on"] == "front.bottom"
    # a pair of tapers is (left, right): the steep side of dust_tr is next to the lid
    d = 19.0
    xs = sorted(s["from"][0] for s in panel(r, "dust_tr")["outline"] if abs(s["from"][1] - 139) < 1e-6)
    assert approx(xs, [80 + d * math.tan(math.radians(8)), 120 - d * math.tan(math.radians(20))])


def test_tuck_end_tear_option():
    r = odl.resolve(example("02"), {"opening": "tear"})
    assert r["valid"]
    lines = {ln["name"]: ln for ln in r["pieces"][0]["lines"]}
    perfs = [n for n, ln in lines.items() if ln["kind"]["name"] == "perf"]
    assert sorted(perfs) == ["tear[front]", "tear[left]", "tear[right]"]
    for n in perfs:
        assert lines[n]["kind"]["args"]["cut"] == 3 and lines[n]["kind"]["args"]["tie"] == 1   # from the process
        assert lines[n]["segments"][0]["from"][1] == 105 and lines[n]["segments"][0]["to"][1] == 105
    assert approx(lines["tear[right]"]["segments"][0]["from"], [80, 105])
    assert approx(lines["tear[left]"]["segments"][0]["to"], [239.55, 105])
    relief = lines["relief"]
    assert relief["kind"]["name"] == "half_cut" and relief["kind"]["args"] == {"side": "outside", "depth": 0.5}
    assert approx(relief["segments"][0]["from"], [120, 105]) and approx(relief["segments"][0]["to"], [200, 105])


def test_tuck_end_vents_and_window_off():
    r = odl.resolve(example("02"), {"vents": 3, "window": False})
    assert r["valid"]
    back = panel(r, "back")
    assert len(back["holes"]) == 3 and "holes" not in panel(r, "front")
    xs = sorted(round((bbox(h)[0] + bbox(h)[2]) / 2, 3) for h in back["holes"])
    assert xs == [148.0, 160.0, 172.0]
    assert [ln["name"] for ln in r["pieces"][0]["lines"]] == ["vent[0]", "vent[1]", "vent[2]"]


# ---- 03 tray and lid ----------------------------------------------------------------

def test_tray_and_lid():
    r = resolve_example("03")
    tray, lid = r["pieces"]
    assert (tray["name"], lid["name"]) == ("tray", "lid") and tray["title"] == "Tray"
    assert approx(tray["bbox"], [-40, -40, 240, 180])
    assert approx(lid["bbox"], [-25, -25, 227.9, 167.9])
    assert len(tray["panels"]) == 9 and len(lid["panels"]) == 9
    # a notch on each lid side wall: 6 mm deep, 24 mm long, with two quarter arcs
    for name, x_edge, x_deep in (("lid_left", -25, -19), ("lid_right", 227.9, 221.9)):
        pan = panel(r, name)
        assert "holes" not in pan
        arcs = [s for s in pan["outline"] if s["type"] == "arc"]
        assert len(arcs) == 2 and all(abs(math.hypot(s["from"][0] - s["center"][0],
                                                     s["from"][1] - s["center"][1]) - 6) < 1e-3 for s in arcs)
        xs = [p for s in pan["outline"] for p in (s["from"][0], s["to"][0])]
        assert (min(xs) if x_edge < 0 else max(xs)) == x_edge
        ys = sorted(s["from"][1] for s in arcs) + sorted(s["to"][1] for s in arcs)
        assert approx(min(ys), 71.45 - 12) and approx(max(ys), 71.45 + 12)
        notch = 6 * 12 + math.pi * 36 / 2
        assert abs(pan["area"] - (25 * 142.9 - notch)) < 1e-2
    # the notch is part of the outline and is not listed as a line again
    assert lid["lines"] == []
    f = r["foldings"][0]
    assert f["bases"] == ["tray_base", "lid_top"]
    assert f["fits"] == [{"piece": "lid", "relation": "sits_on", "target": "tray", "open": 0}]
    assert all(j["verified"] for j in f["joins"]) and len(f["joins"]) == 8


# ---- 04 solved profile ------------------------------------------------------------

def test_solved_profile_example():
    r = resolve_example("04")
    cover = panel(r, "cover")
    assert abs(cover["area"] - (100 * 70 - (100 - 25 * math.pi) - 100 * math.pi)) < 1e-3
    h = hinge(r, "spine")
    assert h["panels"] == ["cover", "flap"]
    assert approx(h["segments"][0]["from"], [100, 0]) and approx(h["segments"][0]["to"], [100, 60])
    assert r["foldings"][0]["steps"][0]["folds"] == [{"hinge": "spine", "angle": 180, "source": "authored"}]
    assert line(r, "tear")["kind"]["args"]["tie"] == 2


# ---- 05 pillow pack -------------------------------------------------------------------

def test_pillow_curved_hinges():
    r = resolve_example("05")
    assert r["valid"]
    for name in ("flap_a[front]", "flap_b[front]", "flap_a[back]", "flap_b[back]"):
        h = hinge(r, name)
        assert h["curved"] is True and len(h["segments"]) == 1 and h["segments"][0]["type"] == "arc"
        s = h["segments"][0]
        assert abs(math.hypot(s["to"][0] - s["from"][0], s["to"][1] - s["from"][1]) - 70) < 1e-6    # chord
        assert s["from"][0] < s["to"][0]                                                           # left to right
    assert approx(bbox(hinge(r, "flap_a[front]")["segments"]), [0, 0, 70, 12])       # curves into the panel
    assert approx(bbox(hinge(r, "flap_b[front]")["segments"]), [0, 108, 70, 120])
    assert approx(box(r, "back"), [70, 0, 140, 120])
    assert approx(box(r, "flap_a[back]"), [70, -12, 140, 12])
    assert approx(r["pieces"][0]["bbox"], [-10, -12, 140, 132])
    # the thumb notch: a 14 mm circle centred on the rim of the flap
    arcs = [s for s in panel(r, "flap_a[front]")["outline"] if s["type"] == "arc"
            and abs(math.hypot(s["from"][0] - s["center"][0], s["from"][1] - s["center"][1]) - 7) < 1e-3]
    assert arcs and all(approx(s["center"], [35, -12]) for s in arcs)
    f = r["foldings"][0]
    assert f["joins"][0]["verified"] is True


# ---- 06 counter tray ------------------------------------------------------------------

def test_counter_tray_mirror():
    r = resolve_example("06")
    assert approx(box(r, "base"), [0, 0, 241.5, 161.5])
    assert approx(box(r, "right_side.side"), [241.5, 0, 301.5, 161.5])
    assert approx(box(r, "left_side.side"), [-60, 0, 0, 161.5])
    h = hinge(r, "left_side.side")
    assert h["panels"] == ["base", "left_side.side"] and h["kind"]["name"] == "score"
    assert approx(h["segments"][0]["from"], [0, 0]) and approx(h["segments"][0]["to"], [0, 161.5])
    # the mirrored ear: its tapered side is again next to the base, now at its right end
    ear = panel(r, "left_side.ear_front")
    assert approx(bbox(ear["outline"]), [-60, -55, 0, 0])
    side_b = [s for s in ear["outline"] if s.get("name") == "side_b"][0]
    assert approx(sorted([side_b["from"][0], side_b["to"][0]]), [-55 * TAN10, 0])
    assert hinge(r, "left_side.ear_front")["panels"] == ["left_side.side", "left_side.ear_front"]


def test_counter_tray_tab_and_outputs():
    r = resolve_example("06")
    tab = panel(r, "right_side.lock.tab")
    assert approx(bbox(tab["outline"]), [301.5, 65.75, 309.5, 95.75])
    arcs = [s for s in tab["outline"] if s["type"] == "arc"]
    assert len(arcs) == 2 and all(abs(math.hypot(s["from"][0] - s["center"][0],
                                                 s["from"][1] - s["center"][1]) - 3) < 1e-6 for s in arcs)
    h = hinge(r, "right_side.lock.tab")
    assert h["kind"]["args"]["side"] == "inside"
    assert approx(h["segments"][0]["from"], [301.5, 65.75]) and approx(h["segments"][0]["to"], [301.5, 95.75])
    assert approx(bbox(panel(r, "left_side.lock.tab")["outline"]), [-68, 65.75, -60, 95.75])
    # the side wall's right edge: cut, hinge part, cut
    right = [s for s in panel(r, "right_side.side")["outline"] if s["from"][0] == 301.5 and s["to"][0] == 301.5]
    assert [("kind" in s) for s in sorted(right, key=lambda s: s["from"][1])] == [True, False, True]
    out = r["design"]["outputs"]
    assert approx(out["blank_length"]["value"], 377.5) and approx(out["blank_width"]["value"], 281.5)
    assert out["blank_length"]["label"] == {"text": "Blank length", "translations": {"ko": "전개 길이"}}
    (dim,) = r["pieces"][0]["dimensions"]
    assert dim["name"] == "d_base" and approx(dim["from"], [0, 0]) and approx(dim["to"], [241.5, 0])
    assert dim["offset"] == -75 and dim["label"] == "Base"
    assert r["design"]["parameters"]["tab_width"]["shown"] is True
    assert r["materials"][0]["caliper"] == 1.5


def test_counter_tray_options():
    r = odl.resolve(example("06"), {"tabs": False, "grade": "b_flute"})
    assert r["valid"]
    names = [p["name"] for p in r["pieces"][0]["panels"]]
    assert not any("lock" in n for n in names) and len(names) == 9
    assert approx(box(r, "base"), [0, 0, 243, 163]) and r["materials"][0]["caliper"] == 3
    assert r["design"]["parameters"]["tab_width"]["shown"] is False


def test_counter_tray_fold_all_to_defaults():
    r = resolve_example("06")
    folds = {x["hinge"]: x["angle"] for x in r["foldings"][0]["steps"][0]["folds"]}
    assert len(folds) == 10
    assert folds["front"] == 90 and folds["left_side.ear_back"] == 90
    assert folds["right_side.lock.tab"] == -90 and folds["left_side.lock.tab"] == -90
    assert not [d for d in r["diagnostics"] if d["code"] == "W420"]
