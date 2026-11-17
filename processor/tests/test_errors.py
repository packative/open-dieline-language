"""Diagnostics: one test per code the task names, and the position of each."""
import odl
from conftest import codes, design, errors, example


def only(result, code):
    assert result["valid"] is False
    errs = [d for d in result["diagnostics"] if d["severity"] == "error"]
    assert [d["code"] for d in errs] == [code], result["diagnostics"]
    assert errs[0].get("line", 0) >= 1 and errs[0].get("column", 0) >= 1
    return errs[0]


def test_e100_and_e101():
    d = only(odl.resolve("odl 0.3\ndesign d { panel = 3 }"), "E100")
    assert (d["line"], d["column"]) == (2, 18)
    only(odl.resolve("odl 0.3\ndesign d { let line = 3mm }"), "E100")        # a reserved word as a name
    only(odl.resolve("design d { }"), "E101")
    only(odl.resolve("odl 1.0\ndesign d { }"), "E101")


def test_e201_parameter_out_of_range():
    d = only(odl.resolve(example("00"), {"L": 500}), "E201")
    assert d["line"] == 6 and d["values"] == {"value": 500, "range": [30, 300]}
    only(odl.resolve(example("00"), {"L": "10mm"}), "E201")
    only(odl.resolve(example("02"), {"opening": "zip"}), "E201")
    only(odl.resolve(example("02"), {"window": 3}), "E201")
    only(odl.resolve(example("02"), {"vents": 2.5}), "E201")
    only(odl.resolve(example("00"), {"nope": 1}), "E200")
    only(design("param L: length = 10mm in 20mm..30mm"), "E201")


def test_e202_failed_require_stops_evaluation():
    r = odl.resolve(example("01"), {"W": 400})
    d = only(r, "E202")
    assert "W is the shorter side" in d["message"] and d["line"] == 33
    assert d["values"]["left"] == "400mm" and d["values"]["right"] == "300mm"
    assert r["pieces"] == []                       # no geometry was made


def test_e203_unit_mismatch():
    only(design("let a = 5mm + 3deg"), "E203")
    only(design("param L: length = 10mm\n let a = L + 5"), "E203")
    only(design("let a = 5mm * 3deg"), "E203")
    only(design("require 5mm > 3deg"), "E203")
    only(design("require 5mm"), "E203")
    only(design("panel p = rect(10deg, 5mm)"), "E203")
    only(design("panel p = rect(10mm, 5mm)\n panel q = extend(5mm) on p"), "E203")


def test_e200_unknown_name():
    d = only(design("panel p = rect(10mm, missing)"), "E200")
    assert "missing" in d["message"] and d["line"] == 4
    only(design("panel p = rect(10mm, 5mm)\n panel q = extend(3mm) on r.top"), "E200")
    only(design("panel p = rect(10mm, 5mm)\n panel p = rect(1mm, 1mm) at (20mm, 0mm)"), "E200")
    only(design("let a = b\n let b = 2mm"), "E200")           # declared later in the text
    only(design("param mode: enum(a, b) = a\n let x = mode == c + 1"), "E200")


def test_e210_division_by_zero():
    only(design("let a = 5mm / 0"), "E210")
    only(design("let a = acos(2)"), "E210")


def test_e220_selector_matches_nothing():
    d = only(design("panel p = circle(20mm)\n panel q = extend(5mm) on p.top"), "E220")
    assert d["entities"] == ["p"]
    only(design("panel p = rect(10mm, 5mm)\n let d = p.depth"), "E220")
    only(design("panel p = rect(10mm, 5mm)\n panel q = rect(10mm, 5mm) at (30mm, 0mm)\n let h = p ~ q"), "E220")
    only(design("panel p = rect(10mm, 5mm)\n let e = p.outer"), "E220")


def test_e221_selector_matches_several():
    u_shape = "panel p = path { move (0,0) line to (30,0) line to (30,20) line to (20,20) line to (20,10) " \
              "line to (10,10) line to (10,20) line to (0,20) close }"
    d = only(design(u_shape + "\n panel q = extend(5mm) on p.top"), "E221")
    assert "3 straight edges" in d["message"]
    only(design("panel p = path { move (0,0) line to (30,0) as a line to (30,20) as a line to (0,20) close }\n"
                "let l = p.a.length"), "E221")


def test_e301_outline():
    only(design("panel p = path { move (0,0) line to (10,10) line to (10,0) line to (0,10) close }"), "E301")


def test_e302_overlapping_panels():
    d = only(design("panel p = rect(50mm, 40mm)\n panel q = rect(50mm, 40mm) at (25mm, 0mm)"), "E302")
    assert d["entities"] == ["p", "q"] and abs(d["values"]["area"] - 1000) < 1e-6
    # a flap that is too deep runs into its neighbour
    only(design("panel p = rect(50mm, 40mm)\n panel a = extend(30mm) on p.top\n panel r = extend(20mm) on p.right\n"
                "panel b = extend(30mm) on r.top\n panel c = extend(40mm) on b.left"), "E302")
    # touching along an edge or at a point is not overlap
    assert design("panel p = rect(50mm, 40mm)\n panel a = extend(30mm) on p.top\n panel r = extend(20mm) on p.right\n"
                  "panel b = extend(30mm) on r.top")["valid"]
    r = odl.resolve(example("01"), {"L": 100, "W": 100, "H": 60, "glue_width": 50})
    assert r["valid"]


def test_e304_e305_e306_hinges_and_cuts():
    only(design("panel p = rect(50mm, 40mm)\n panel q = rect(50mm, 40mm) at (60mm, 0mm)\n hinge h: p ~ q"), "E304")
    only(design("panel p = rect(50mm, 40mm)\n panel q = extend(9mm) on p.top\n"
                "draw cut c in p = circle(10mm) at (25mm, 40mm)"), "E304")
    only(design("panel p = rect(50mm, 40mm)\n panel q = rect(50mm, 40mm) at (60mm, 0mm)"), "E305")
    only(design("panel p = rect(50mm, 40mm)\n draw cut c in p = rect(10mm, 60mm) at (20mm, -10mm)"), "E306")


def test_e250_failed_check_reports_both_sides():
    r = design("""
        panel front = rect(80mm, 60mm)
        panel right = extend(30mm) on front.right
        draw cut window in front = rect(20mm, 20mm) at (59mm, 20mm)
        check min_gap(cut, crease) >= 1.5mm "No cut close to a crease"
        check front.width == right.width "Walls are equal"
        check front.height == right.height
        output still = front.width
    """)
    assert r["valid"] is False and errors(r) == ["E250", "E250"]
    gap, width = [d for d in r["diagnostics"] if d["code"] == "E250"]
    assert gap["values"]["left"] == "1mm" and gap["values"]["right"] == "1.5mm"
    assert gap["values"]["between"] == ["`window`", "hinge `right`"]
    assert "No cut close to a crease" in gap["message"] and gap["line"] == 8
    assert width["values"]["left"] == "80mm" and width["values"]["right"] == "30mm"
    # a failed check does not stop evaluation: geometry and outputs are still there
    assert len(r["pieces"][0]["panels"]) == 2 and r["design"]["outputs"]["still"]["value"] == 80
    r = odl.resolve(example("01"), {"L": 1200, "W": 800})
    assert errors(r) == ["E250"] and "Blank fits the corrugator width" in r["diagnostics"][0]["message"]
    assert r["diagnostics"][0]["values"]["left"] == "4044mm" and r["diagnostics"][0]["values"]["right"] == "2400mm"


def test_process_gap_is_an_implicit_check():
    r = design("process { min_cut_fold_gap: 3mm }\n panel a = rect(80mm, 60mm)\n panel b = extend(30mm) on a.right\n"
               "draw cut w in a = rect(20mm, 20mm) at (58mm, 20mm)")
    assert errors(r) == ["E250"] and r["diagnostics"][0]["values"]["left"] == "2mm"


def test_x_unsupported():
    d = only(design("panel p = rect(50mm, 40mm)\n"
                    "split s: p along path { move (0mm, 10mm) line to (50mm, 10mm) } as crease into a, b"),
             "X-UNSUPPORTED")
    assert "split" in d["message"] and (d["line"], d["column"]) == (5, 1)
    d = only(odl.resolve('odl 0.3\nimport "closures.odl" as closures\ndesign d { }'), "X-UNSUPPORTED")
    assert "import" in d["message"] and d["line"] == 2


def test_warnings_do_not_invalidate():
    r = design("panel p = rect(50mm, 40mm)\n draw cut w in p = rect(10mm, 10mm) at (20mm, 10mm)\n"
               "draw crease c in p = path { move (0mm, 15mm) line to (50mm, 15mm) }")
    assert r["valid"] and codes(r) == ["W321"]
    r = design("panel p = rect(50mm, 40mm)\n draw annotation a in p = path { move (0mm, 15mm) line to (70mm, 15mm) }")
    assert r["valid"] and codes(r) == ["W310"]
    r = design("panel p = path { move (0,0) line to (50,0) kind crease line to (50,40) line to (0,40) close }")
    assert r["valid"] and codes(r) == ["W320"]


def test_folding_diagnostics():
    base = "panel a = rect(50mm, 40mm)\n panel b = extend(20mm) on a.right\n panel c = extend(20mm) on a.left\n"
    assert errors(design(base + "folding f { step { fold b, b to 90deg } }")) == ["E401"]
    assert errors(design(base + "folding f { step { fold b to 200deg } }")) == ["E402"]
    assert errors(design(base + "folding f { base: [a, b] }")) == ["E403"]
    assert errors(design(base + "folding f { join glue j: b.inside to c.top }")) == ["E422"]
    r = design(base + "folding f { step { fold b, ghost to 90deg } }")
    assert r["valid"] and codes(r) == ["W410"]
    r = design(base + "folding f { step { fold b to -90deg } }")
    assert r["valid"] and codes(r) == ["W420"]
    # a join that does not hold: the two flaps stand 50 mm apart
    r = design(base + "folding f { step { fold b, c to 90deg } join glue j: b.inside to c.inside }")
    (d,) = [x for x in r["diagnostics"] if x["severity"] == "error"]
    assert d["code"] == "E421" and abs(d["values"]["distance"] - 50) < 1e-6 and d["values"]["step"] == 1
    assert r["foldings"][0]["joins"][0]["verified"] is False
    # folded flat onto the base they do meet it, inside to inside
    r = design(base + "folding f { step { fold b to 180deg } join contact j: b.inside to a.inside }")
    assert r["valid"] and r["foldings"][0]["joins"][0]["measured"]["overlap"] == 800


def test_closing_hinge_is_verified():
    ring = """
        panel a = rect(40mm, 40mm)
        panel b = extend(40mm) on a.right
        panel c = extend(40mm) on b.top
        panel d = extend(40mm) on a.top
        hinge close_it: c ~ d
    """
    r = design(ring + "folding f { step { fold b, c, d, close_it to 0deg } }")
    assert r["valid"]
    fold = [x for x in r["foldings"][0]["steps"][0]["folds"] if x["hinge"] == "close_it"][0]
    assert fold["closing"] is True
    r = design(ring + "folding f { step { fold close_it to 90deg } }")
    assert errors(r) == ["E420"]
