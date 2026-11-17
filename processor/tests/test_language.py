"""Constructs of the language, one by one."""
import math

import odl
from conftest import approx, bbox, codes, design, errors, hinge, line, panel


def ok(result):
    assert result["valid"], result["diagnostics"]
    return result


def test_units_and_dimension_rules():
    r = ok(design("""
        let a = 1in + 1cm + 1pt
        let ratio = 30mm / 60mm
        let area = 10mm * 20mm
        panel p = rect(a, sqrt(area) * ratio * 4)
        output w = p.width
        output h = p.height
        output ang = atan2(10mm, 10mm) + 0.5rad
        output half = 50%
        output n = floor(7 / 2)
        output t = if a > 0 then 1.5s else 2s
        output big = max(1mm, 2mm, a) == a
    """))
    out = r["design"]["outputs"]
    assert abs(out["w"]["value"] - (25.4 + 10 + 25.4 / 72)) < 1e-3
    assert abs(out["h"]["value"] - math.sqrt(200) * 2) < 1e-3
    assert abs(out["ang"]["value"] - (45 + math.degrees(0.5))) < 1e-6 and out["ang"]["type"] == "angle"
    assert out["half"]["value"] == 0.5 and out["n"] == {"value": 3, "type": "int"}
    assert out["t"]["value"] == 1.5 and out["big"]["value"] is True


def test_plain_numbers():
    r = ok(design("panel p = rect(100, 60)\n draw cut c in p = circle(10) at (50, 30)"))
    assert approx(bbox(panel(r, "p")["outline"]), [0, 0, 100, 60])
    assert "E203" in codes(design("param L: length = 10mm\n let x = L + 5"))
    ok(design("param L: length = 10mm\n require L > 0\n let x = L + 0"))


def test_comparison_uses_the_drawing_tolerance():
    ok(design("require 10mm == 10.005mm\n require not (10mm < 10.005mm)\n require 10mm <= 9.995mm"))
    assert errors(design("require 10mm == 10.02mm")) == ["E202"]
    ok(design("drawing { tolerance: 0.1mm }\n require 10mm == 10.05mm"))
    assert errors(design("require 0.1 + 0.2 == 0.3")) == ["E202"]        # numbers are compared exactly


def test_shapes():
    r = ok(design("""
        panel a = rect(40mm, 20mm, round: 5mm)
        draw cut c in a = circle(6mm) at (10mm, 10mm)
        draw cut s in a = slot(12mm, 4mm) at (28mm, 6mm)
        draw cut e in a = ellipse(10mm, 4mm) at (28mm, 14mm)
        draw cut g in a = polygon(6, 5mm) at (20mm, 10mm) rotate 30deg
        draw cut q in a = rect(4mm, 4mm, chamfer: 1mm, origin: center) at (36mm, 10mm)
    """))
    a = panel(r, "a")
    assert len(a["holes"]) == 5
    assert sum(1 for s in a["outline"] if s["type"] == "arc") == 4
    want = 40 * 20 - (4 - math.pi) * 25 - math.pi * 9 - (8 * 4 + math.pi * 4) - math.pi * 5 * 2 \
        - 6 * 0.5 * 2.5 * 2.5 * math.sin(math.radians(60)) - (16 - 2)
    assert abs(a["area"] - want) < 0.02          # the ellipse is four Bezier segments
    assert approx(bbox(line(r, "s")["segments"]), [22, 4, 34, 8])
    assert approx(bbox(line(r, "c")["segments"]), [7, 7, 13, 13])
    assert {s["type"] for s in line(r, "e")["segments"]} == {"bezier"}
    assert errors(design("panel a = rect(40mm, 20mm, round: 11mm)")) == ["E303"]
    assert errors(design("panel a = extend(10mm)")) == ["E303"]


def test_free_panel_placement():
    r = ok(design("""
        panel a = rect(40mm, 20mm)
        panel b = rect(20mm, 10mm) at (40mm, 0mm) rotate 90deg mirrored
        hinge h: a ~ b
        draw cut c in b = circle(2mm) at (-5mm, 5mm)
    """))
    # mirrored: x becomes -x (-20..0); turned by 90 degrees: x -10..0, y -20..0; moved to (40, 0)
    assert approx(bbox(panel(r, "b")["outline"]), [30, -20, 40, 0])
    assert panel(r, "b")["frame"] == {"origin": [40.0, 0.0], "rotate": 90.0}
    # draw in a free panel: coordinates are read in the turned frame
    assert approx(bbox(line(r, "c")["segments"]), [34, -6, 36, -4])
    assert approx(hinge(r, "h")["segments"][0]["from"], [30, 0])


def test_extend_arguments():
    r = ok(design("""
        panel a = rect(100mm, 50mm)
        panel t = extend(20mm, inset: (5mm, 10mm), taper: (0deg, 45deg), round: (0mm, 4mm)) on a.top
        panel b = extend(20mm, chamfer: 3mm) on a.bottom
        panel l = extend(20mm, taper: -10deg) on a.left
    """))
    t = panel(r, "t")
    assert approx(bbox(t["outline"]), [5, 50, 90, 70])
    arcs = [s for s in t["outline"] if s["type"] == "arc"]
    assert len(arcs) == 1 and arcs[0]["from"][0] > 60            # the second value is the right side
    h = hinge(r, "t")
    assert approx(h["segments"][0]["from"], [5, 50]) and approx(h["segments"][0]["to"], [90, 50])
    assert len(panel(r, "b")["outline"]) >= 6
    lb = bbox(panel(r, "l")["outline"])
    assert approx(lb, [-20, -20 * math.tan(math.radians(10)), 0, 50 + 20 * math.tan(math.radians(10))])
    assert errors(design("panel a = rect(100mm, 50mm)\n panel t = extend(20mm, inset: 60mm) on a.top")) == ["E303"]


def test_from_to_and_edge_properties():
    r = ok(design("""
        panel a = rect(100mm, 50mm)
        for i in 0..2 {
          panel tab[i] = extend(8mm) on a.top from 10mm + i * 30mm to 30mm + i * 30mm
        }
        panel side = extend(10mm) on a.right from 20% to 60%
        output n = len(tab)
        output top_len = a.top.length
        output mid = distance(a.top.mid, a.top @ 50%)
        output start_x = distance(a.top.start, a.left.end)
        output q = distance(a.right @ 10mm, a.bottom.end)
        output d = side.depth
        output hl = side.length
    """))
    assert approx(bbox(panel(r, "tab[1]")["outline"]), [40, 50, 60, 58])
    assert approx(bbox(panel(r, "side")["outline"]), [100, 10, 110, 30])
    out = {k: v["value"] for k, v in r["design"]["outputs"].items()}
    assert out == {"n": 3, "top_len": 100, "mid": 0, "start_x": 0, "q": 10, "d": 10, "hl": 20}
    assert errors(design("panel a = rect(100mm, 50mm)\n panel b = extend(5mm) on a.top from 60mm to 120mm")) == ["E312"]


def test_path_arcs_fillets_and_labels():
    r = ok(design("""
        panel a = path {
          move (0mm, 0mm)
          line to (40mm, 0mm) fillet 5mm
          line to (40mm, 30mm) as east chamfer 4mm
          arc to (20mm, 30mm) radius 10mm ccw as dome
          arc to (0mm, 30mm) bulge -1
          close fillet 0mm
        }
        panel f = extend(6mm) on a.east
        output east = a.east.length
        output dome = a.dome.length
        output chord = a.dome.chord
    """))
    out = {k: v["value"] for k, v in r["design"]["outputs"].items()}
    assert out["east"] == 30                         # an edge keeps its declared extent, corner to corner
    assert abs(out["dome"] - math.pi * 10) < 1e-3 and out["chord"] == 20
    h = hinge(r, "f")                                # the hinge is the straight part that remains
    assert approx(h["segments"][0]["from"], [40, 5]) and approx(h["segments"][0]["to"], [40, 26])
    kinds = [s["type"] for s in panel(r, "a")["outline"]]
    assert kinds.count("arc") == 3
    assert errors(design("panel a = path { move (0,0) line to (10,0) arc to (10,30) radius 10 close }")) == ["E303"]
    assert errors(design("panel a = path { move (0,0) line to (10,0) line to (10,10) line to (0,10) }")) == ["E301"]


def test_attached_path_outline_uses_the_hinge_frame():
    r = ok(design("""
        panel a = rect(60mm, 40mm)
        panel tongue = path {
          move (a.top.length, 0mm)
          line to (a.top.length - 5mm, 12mm) as flank
          line to (5mm, 12mm)
          line to (0mm, 0mm)
        } on a.top
        panel below = path { move (60mm, 0mm) line to (60mm, 8mm) line to (0mm, 8mm) line to (0mm, 0mm) } on a.bottom
        panel right = path { move (40mm, 0mm) line to (40mm, 8mm) line to (20mm, 8mm) line to (0mm, 0mm) } on a.right
    """))
    assert approx(bbox(panel(r, "tongue")["outline"]), [0, 40, 60, 52])
    assert approx(bbox(panel(r, "below")["outline"]), [0, -8, 60, 0])
    # on a right edge the origin is the top end and x runs down: the slanted side is at the top
    pts = {(round(s["from"][0], 3), round(s["from"][1], 3)) for s in panel(r, "right")["outline"]}
    assert pts == {(60.0, 0.0), (68.0, 0.0), (68.0, 20.0), (60.0, 40.0)}
    assert errors(design("panel a = rect(60mm, 40mm)\n"
                         "panel t = path { move (0mm, 0mm) line to (0mm, 5mm) line to (60mm, 0mm) } on a.top")) == ["E310"]


def test_hinge_statement_and_along():
    r = ok(design("""
        panel a = rect(50mm, 40mm)
        panel b = rect(50mm, 40mm) at (50mm, 0mm)
        hinge spine: a ~ b along path { move (50, 5) line to (50, 35) } as perf_crease(cut: 4mm, crease: 4mm) { angle: 90deg }
        output l = spine.length
        output k = (a ~ b).kind == perf_crease
    """))
    h = hinge(r, "spine")
    assert approx(h["segments"][0]["from"], [50, 5]) and h["angle"] == 90
    assert r["design"]["outputs"]["l"]["value"] == 30 and r["design"]["outputs"]["k"]["value"] is True
    # the rest of the shared boundary is untooled
    right = [s for s in panel(r, "a")["outline"] if s["from"][0] == 50 and s["to"][0] == 50]
    assert len(right) == 3 and not any("kind" in s for s in right)
    assert r["foldings"][0]["name"] == "default"
    assert r["foldings"][0]["steps"][0]["folds"] == [{"hinge": "spine", "angle": 90, "source": "default"}]
    assert errors(design("panel a = rect(50mm, 40mm)\n panel b = rect(50mm, 40mm) at (60mm, 0mm)\n hinge h: a ~ b")) == ["E304"]
    assert errors(design("panel a = rect(50mm, 40mm)\n panel b = extend(5mm) on a.top as cut")) == ["E231"]


def test_cuts_apply_where_the_statement_stands():
    r = ok(design("""
        panel a = rect(50mm, 40mm)
        let before = a.area
        draw cut w in a = rect(10mm, 10mm) at (20mm, 15mm)
        let after = a.area
        output diff = (before - after) / 1mm
        draw cut n = circle(10mm) at (0mm, 20mm)
        check a.left.length == 40mm
        output area = a.area / 1mm
    """))
    assert r["design"]["outputs"]["diff"]["value"] == 100
    assert abs(r["design"]["outputs"]["area"]["value"] - (2000 - 100 - math.pi * 25 / 2)) < 1e-3
    assert [ln["name"] for ln in r["pieces"][0]["lines"]] == ["w"]


def test_text_dimension_nick():
    r = ok(design("""
        process { nick_width: 0.5mm }
        panel a = rect(50mm, 40mm)
        panel b = extend(20mm) on a.right
        text note in b = "GLUE" [ko: "풀"] at b.center { height: 4mm, anchor: start, x_layer: "notes" }
        dimension d = a.bottom.start to a.bottom.end { offset: -8mm, label: "L", along: x }
        nick a.top @ 25%
        nick b.outer @ 10mm { width: 0.3mm }
    """))
    piece = r["pieces"][0]
    (t,) = piece["texts"]
    assert t["string"] == {"text": "GLUE", "translations": {"ko": "풀"}} and approx(t["at"], [60, 20])
    assert t["height"] == 4 and t["anchor"] == "start" and t["attributes"] == {"x_layer": "notes"}
    assert piece["dimensions"][0]["along"] == "x"
    assert [(n["on"], n["width"]) for n in piece["nicks"]] == [("a.top", 0.5), ("b.outer", 0.3)]
    assert approx(piece["nicks"][0]["at"], [12.5, 40]) and approx(piece["nicks"][1]["at"], [70, 10])
    assert errors(design("panel a = rect(50mm, 40mm)\n nick a.top @ 50%")) == ["E204"]
    assert errors(design("process { nicks: none }\n panel a = rect(5mm, 4mm)\n nick a.top @ 50% { width: 1mm }")) == ["E205"]


def test_kinds():
    r = ok(design("""
        process { rule: 0.71mm  crease_width: 1.2mm }
        panel a = rect(50mm, 40mm)
        panel b = extend(10mm) on a.top as crease(side: inside)
        draw x_wave(action: cutting, tool: "W12", pitch: 3mm) wave in a = path { move (5, 20) line to (45, 20) }
        draw perf(cut: 3mm, tie: 1mm, pattern: zipper) zip in a = path { move (0, 30) line to (50, 30) }
        draw glue_area(face: inside) glue in a = rect(10mm, 5mm) at (5mm, 5mm)
        draw cut(bridges: 2, bridge_width: 0.5mm) slit in a = path { move (20, 5) line to (40, 5) }
    """))
    assert hinge(r, "b")["kind"] == {"name": "crease", "args": {"side": "inside", "width": 1.2, "rule": 0.71},
                                     "class": "tooling"}
    w = line(r, "wave")["kind"]
    assert w["class"] == "tooling" and w["args"]["tool"] == "W12" and w["args"]["pitch"] == 3 and w["args"]["fold"] is False
    assert line(r, "zip")["kind"]["args"]["angle"] == 45
    assert line(r, "glue")["kind"]["class"] == "print" and line(r, "slit")["kind"]["args"]["bridges"] == 2
    assert "holes" not in panel(r, "a")
    assert errors(design("panel a = rect(5mm, 4mm)\n draw crease(depth: 1mm) c in a = path { move (0,1) line to (5,1) }")) == ["E230"]
    assert errors(design("panel a = rect(5mm, 4mm)\n draw emboss e in a = path { move (0,1) line to (5,1) }")) == ["E231"]


def test_for_if_and_indexed_names():
    r = ok(design("""
        param n: int = 3 in 0..5
        param mode: enum(a "Mode A", b) = a
        panel p = rect(100mm, 40mm)
        for i in 1..n {
          let x = i * 20mm
          draw cut hole[i] in p = circle(5mm) at (x, 20mm)
        }
        for d in [5mm, 10mm] {
          draw annotation mark[d] in p = path { move (0mm, d) line to (100mm, d) }
        }
        if mode == b { draw cut extra in p = circle(2mm) at (5mm, 35mm) }
        else if n > 2 { draw cut other in p = circle(2mm) at (95mm, 35mm) }
        output count = len(hole)
        output second = hole[2].area / 1mm
    """))
    names = [ln["name"] for ln in r["pieces"][0]["lines"]]
    assert names == ["hole[1]", "hole[2]", "hole[3]", "mark[5]", "mark[10]", "other"]
    assert r["design"]["outputs"]["count"]["value"] == 3
    assert r["design"]["parameters"]["mode"]["values"] == [{"name": "a", "label": "Mode A"}, {"name": "b"}]
    assert errors(design("panel p = rect(9mm, 9mm)\n for i in 0..1 { draw cut h in p = circle(1mm) at (3mm, 3mm) }")) == ["E242"]
    r0 = ok(odl.resolve("odl 0.3\ndesign d { param n: int = 0\n panel p = rect(9mm, 9mm)\n"
                        "for i in 1..n { draw cut h[i] in p = circle(1mm) at (3mm, 3mm) } }"))
    assert r0["pieces"][0]["lines"] == []


COMPONENTS = """
component tuck(depth: length, tuck_depth: length = 10mm) on edge {
  require tuck_depth < depth "tuck too deep"
  panel lid = extend(depth) on edge
  panel tongue = extend(tuck_depth, inset: 1mm) on lid.outer
  let private = depth * 2
  export lid, tongue
}
component flaps(depth: length) on edge {
  panel flap = extend(depth, taper: (0deg, 20deg)) on edge
  export flap
}
component hole(target: panel, d: length = 6mm, style: enum(round, square) = round) {
  if style == round { draw cut bore in target = circle(d) at target.center }
  else { draw cut bore in target = rect(d, d, origin: center) at target.center }
  export bore
}
component marker(size: length = 4mm) {
  draw annotation cross = path { move (0mm, 0mm) line to (size, 0mm) line to (size, size / 2) }
  export cross
}
component run(width: length) {
  let edge_run = path { move (0mm, 0mm) line to (width, 5mm) as upper line to (width, 15mm) as face line to (0mm, 20mm) }
  export edge_run
}
"""


def test_components():
    r = ok(design("""
        param closure: enum(tuck, flaps) = tuck
        panel body = rect(80mm, 50mm)
        use top: (if closure == tuck then tuck(30mm, tuck_depth: 12mm) else flaps(15mm)) on body.top
        use bore: hole(body, style: square)
        use m: marker() at (10mm, 10mm) rotate 90deg
        output dflt = tuck.defaults.tuck_depth
        output lid_h = top.lid.height
    """, COMPONENTS))
    assert approx(bbox(panel(r, "top.tongue")["outline"]), [1, 80, 79, 92])
    assert hinge(r, "top.tongue")["panels"] == ["top.lid", "top.tongue"]
    assert approx(bbox(line(r, "bore.bore")["segments"]), [37, 22, 43, 28])
    assert approx(bbox(line(r, "m.cross")["segments"]), [8, 10, 10, 14])
    assert r["design"]["outputs"]["dflt"]["value"] == 10 and r["design"]["outputs"]["lid_h"]["value"] == 30
    alt = ok(odl.resolve(f"odl 0.3\n{COMPONENTS}\ndesign d {{ param closure: enum(tuck, flaps) = flaps\n"
                         "panel body = rect(80mm, 50mm)\n"
                         "use top: (if closure == tuck then tuck(30mm) else flaps(15mm)) on body.top }"))
    assert [p["name"] for p in alt["pieces"][0]["panels"]] == ["body", "top.flap"]


def test_component_errors():
    assert errors(design("panel b = rect(80mm, 50mm)\n use t: tuck() on b.top", COMPONENTS)) == ["E204"]
    assert errors(design("panel b = rect(80mm, 50mm)\n use t: tuck(5mm) on b.top", COMPONENTS)) == ["E202"]
    assert errors(design("panel b = rect(80mm, 50mm)\n use t: tuck(30mm) on b.top\n let x = t.private", COMPONENTS)) == ["E220"]
    assert errors(design("panel b = rect(80mm, 50mm)\n use t: tuck(30mm) at (0mm, 0mm)", COMPONENTS)) == ["E243"]
    assert errors(design("param c: bool = true\n panel b = rect(80mm, 50mm)\n"
                         "use t: (if c then tuck(30mm) else hole(b)) on b.top", COMPONENTS)) == ["E243"]
    rec = "component a(x: length) on edge { use inner: a(x) on edge }"
    assert errors(design("panel b = rect(80mm, 50mm)\n use t: a(3mm) on b.top", rec)) == ["E241"]
    # a component body does not see the names of the design
    assert errors(design("let secret = 3mm\n panel b = rect(80mm, 50mm)\n use t: c() on b.top",
                         "component c() on edge { panel p = extend(secret) on edge }")) == ["E200"]


def test_mirrored_instance():
    r = ok(design("""
        panel body = rect(80mm, 50mm)
        use a: flaps(15mm) on body.top from 0mm to 30mm
        use b: flaps(15mm) on body.top from 50mm to 80mm mirrored
        use m: marker() at (40mm, 25mm) mirrored
    """, COMPONENTS))
    assert approx(bbox(panel(r, "a.flap")["outline"]), [0, 50, 30, 65])
    # reflected about the perpendicular through the middle of the part: same place, taper at the other end
    fa = sorted(s["from"][0] for s in panel(r, "a.flap")["outline"] if abs(s["from"][1] - 65) < 1e-6)
    fb = sorted(s["from"][0] for s in panel(r, "b.flap")["outline"] if abs(s["from"][1] - 65) < 1e-6)
    t = 15 * math.tan(math.radians(20))
    assert approx(fa, [0, 30 - t])
    assert approx(fb, [50 + t, 80])
    assert approx(bbox(line(r, "m.cross")["segments"]), [36, 25, 40, 27])


def test_follow():
    r = ok(design("""
        use side: run(8mm)
        panel p = path {
          move (0mm, 0mm)
          line to (30mm, 0mm)
          follow side.edge_run
          close
        }
        panel q = extend(5mm) on p.side.face
        output l = p.side.face.length
    """, COMPONENTS))
    assert approx(bbox(panel(r, "p")["outline"]), [0, 0, 38, 20])
    assert r["design"]["outputs"]["l"]["value"] == 10
    assert approx(bbox(panel(r, "q")["outline"]), [38, 5, 43, 15])
    names = {s.get("name") for s in panel(r, "p")["outline"]}
    assert {"side.upper", "side.face"} <= names
    rev = ok(design("""
        use side: run(8mm)
        panel p = path { move (0mm, 20mm) follow side.edge_run reversed mirrored line to (40mm, 0mm) line to (40mm, 20mm) close }
    """, COMPONENTS))
    assert rev["pieces"][0]["panels"][0]["area"] > 0


def test_group_and_mirror_with_cuts():
    r = ok(design("""
        panel body = rect(80mm, 50mm)
        group right {
          panel ear = extend(20mm, taper: (0deg, 10deg)) on body.right from 0mm to 20mm
          draw cut slot_line in ear = path { move (5mm, 5mm) line to (5mm, 15mm) }
          draw cut hole in body = circle(6mm) at (70mm, 25mm)
          text label in ear = "R" at ear.center
        }
        mirror left: right about axis(body.center, 90deg)
        mirror top_left: left about axis(body.center, 0deg)
        output w = left.ear.width
        check left.ear.side_a.length == right.ear.side_a.length
    """))
    assert approx(bbox(panel(r, "left.ear")["outline"]), [-20, 0, 0, 20])
    assert approx(bbox(panel(r, "top_left.ear")["outline"]), [-20, 30, 0, 50])
    assert approx(line(r, "left.slot_line")["segments"][0]["from"], [-5, 5])
    # side_a is the side at the lower end of a vertical hinge, where the panel now lies
    low = [s for s in panel(r, "top_left.ear")["outline"] if s.get("name") == "side_a"][0]
    assert abs(low["from"][1] - low["to"][1]) > 1 and min(low["from"][1], low["to"][1]) < 34
    assert hinge(r, "top_left.ear")["panels"] == ["body", "top_left.ear"]
    assert len(panel(r, "body")["holes"]) == 2          # the third reflection falls on the second hole
    assert approx(bbox(line(r, "left.hole")["segments"]), [7, 22, 13, 28])
    assert [t["name"] for t in r["pieces"][0]["texts"]] == ["right.label", "left.label", "top_left.label"]
    assert errors(design("""
        panel body = rect(80mm, 50mm)
        group g { panel ear = extend(20mm) on body.right }
        mirror h: g about axis(body.center, 45deg)
    """)) == ["E313"]
    assert errors(design("group g { let a = 1mm }\n let b = a")) == ["E200"]


def test_tables_and_materials():
    r = ok(design("""
        param grade: enum(e, b) = b
        table data { e: { caliper: 1.5mm, walls: 1 }  b: { caliper: 3mm, walls: 2 } }
        material board = corrugated { caliper: data[grade].caliper  walls: data[grade].walls  flute: "BC"  x_supplier: "mill" }
        material liner = paper { caliper: 0.2mm }
        piece one of board { panel p = rect(10mm + data[e].caliper, board.bend_radius) }
        check board.grain == none
    """))
    m = r["materials"][0]
    assert m["caliper"] == 3 and m["bend_radius"] == 3.75 and m["x_supplier"] == "mill" and m["grain"] == "none"
    assert r["materials"][1]["bend_radius"] == 0.1
    assert approx(bbox(panel(r, "p")["outline"]), [0, 0, 11.5, 3.75])
    assert errors(design("table t { a: { x: 1mm } }\n let v = t[b].x")) == ["E220"]
    assert errors(design("material m = paper { grain: x }")) == ["E204"]
    assert errors(design("material a = paper { caliper: 1mm }\n material b = paper { caliper: 1mm }\n"
                         "piece p { panel q = rect(5mm, 5mm) }")) == ["E204"]
    w = design("material m = cloth { caliper: 1mm }")
    assert w["valid"] and codes(w) == ["W401"]


def test_pieces_and_bounds():
    r = ok(design("""
        piece a "First" { count: 2  grain_axis: y  panel p = rect(30mm, 20mm) }
        piece b { panel q = rect(50mm, 10mm) }
        check bounds(a).width == 30mm
        output wb = bounds(b).width
        check q.piece == b
    """))
    assert r["pieces"][0]["count"] == 2 and r["pieces"][0]["grain_axis"] == "y"
    assert r["design"]["outputs"]["wb"]["value"] == 50
    assert errors(design("piece a { panel p = rect(3mm, 2mm) }\n piece b { panel q = rect(3mm, 2mm) }\n"
                         "check bounds().width > 0")) == ["E204"]
    assert errors(design("piece a { panel p = rect(3mm, 2mm) }\n panel q = rect(3mm, 2mm)")) == ["E205"]


def test_namespaces():
    # a panel may be named like its role; a hinge is named like its panel; words do not clash
    r = ok(design("""
        param width: length = 20mm { role: width }
        panel wall: wall = rect(width, 30mm)
        panel tuck: tuck = extend(5mm) on wall.top
        output k = tuck.kind == crease
        output l = tuck.length
    """))
    assert r["design"]["parameters"]["width"]["role"] == "width"
    assert r["design"]["outputs"]["k"]["value"] is True and r["design"]["outputs"]["l"]["value"] == 20
    assert errors(design("let a = 1mm\n let a = 2mm")) == ["E200"]
    assert errors(design("panel a = rect(2mm, 2mm)\n let b = a.top.length + c")) == ["E200"]
    assert errors(design("let all = 1mm")) == ["E200"]
    assert errors(design("output o = 1mm\n let b = o")) == ["E200"]
    ok(design("panel p = rect(2mm, 2mm)\n output o = p.width\n output o2 = o * 2\n check o == 2mm"))


def test_position_functions():
    r = ok(design("""
        panel a = rect(50mm, 40mm)
        panel b = extend(20mm) on a.right
        output same = panel_at((60, 10)) == b
        output hk = hinge_at((50, 10)).length
        folding f { base: panel_at((10, 10))  step { fold hinge_at((50, 20)) to 90deg } }
    """))
    assert r["design"]["outputs"]["same"]["value"] is True and r["design"]["outputs"]["hk"]["value"] == 40
    assert r["foldings"][0]["steps"][0]["folds"][0]["hinge"] == "b"
    assert errors(design("panel a = rect(50mm, 40mm)\n let p = panel_at((90, 10))")) == ["E220"]


def test_design_selection_and_limits():
    src = "odl 0.3\ndesign one { panel p = rect(1mm, 1mm) }\ndesign two { panel q = rect(2mm, 2mm) }"
    assert odl.resolve(src)["design"]["name"] == "one"
    assert odl.resolve(src, design="two")["pieces"][0]["panels"][0]["name"] == "q"
    assert errors(odl.resolve(src, design="three")) == ["E200"]
    assert errors(design("panel p = rect(1mm, 1mm)\n for i in 0..20000 { let x = i }")) == ["E240"]
