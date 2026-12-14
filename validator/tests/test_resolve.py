"""The reference processor: every example resolves, matches the schema and exports to DXF."""
import io
import json
from pathlib import Path

import pytest

import odl_lang
from odl_lang.cli import main

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = sorted((ROOT / "examples").glob("*.odl"))
SCHEMA = json.loads((ROOT / "schema" / "odl-resolved.schema.json").read_text(encoding="utf-8"))


def resolve(name: str, **params) -> dict:
    return odl_lang.resolve((ROOT / "examples" / name).read_text(encoding="utf-8"), params)


def outputs(r: dict) -> dict:
    return {k: v["value"] for k, v in r["design"].get("outputs", {}).items()}


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_examples_resolve_valid(path):
    r = odl_lang.resolve(path.read_text(encoding="utf-8"))
    assert r["valid"], r["diagnostics"]
    assert r["pieces"] and all(p["panels"] for p in r["pieces"])


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_examples_match_the_schema(path):
    jsonschema = pytest.importorskip("jsonschema")
    r = odl_lang.resolve(path.read_text(encoding="utf-8"))
    errors = list(jsonschema.Draft202012Validator(SCHEMA).iter_errors(r))
    assert not errors, [e.message for e in errors[:3]]


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_examples_export_readable_dxf(path):
    ezdxf = pytest.importorskip("ezdxf")
    text = odl_lang.odl_to_dxf(path.read_text(encoding="utf-8"))
    doc = ezdxf.read(io.StringIO(text))
    layers = {e.dxf.layer for e in doc.modelspace()}
    assert "CUT" in layers


def test_rsc_blank_size():
    # glue 35 + walls 303, 203, 303, 200; height 156 + two flaps of 101.5
    assert outputs(resolve("01-regular-slotted-container.odl")) == pytest.approx(
        {"blank_length": 1044.0, "blank_width": 359.0})


def test_parameters_change_the_geometry():
    a = outputs(resolve("01-regular-slotted-container.odl"))
    b = outputs(resolve("01-regular-slotted-container.odl", L="400mm"))
    assert b["blank_length"] - a["blank_length"] == pytest.approx(200.0)


def test_wrap_derives_turn_ins_with_mitred_corners():
    r = resolve("08-rigid-box.odl")
    assert outputs(r) == pytest.approx({"sheet_length": 318.0, "sheet_width": 258.0})
    cover = next(p for p in r["pieces"] if p["name"] == "cover")
    assert cover["covers"] == "board"
    turn = next(p for p in cover["panels"] if p["name"] == "cover.front.outer.turn_in")
    xs = sorted({round(pt, 3) for s in turn["outline"] for pt in (s["from"][0], s["to"][0])})
    assert xs == [2.121, 17.121, 166.879, 181.879]


def test_merge_joins_the_halves():
    r = resolve("10-case-from-two-halves.odl")
    names = {p["name"] for p in r["pieces"][0]["panels"]}
    assert {"front", "right", "back", "left", "glue_flap"} <= names
    assert "lower.p1" not in names
    runs = [h for h in r["pieces"][0]["hinges"] if set(h["panels"]) == {"front", "right"}]
    assert len(runs) == 2


def test_split_makes_a_curved_hinge():
    r = resolve("09-curved-front-tray.odl")
    h = next(h for h in r["pieces"][0]["hinges"] if h["name"] == "front_fold")
    assert h.get("curved") and len(h["segments"]) == 3


def test_options_add_and_remove_geometry():
    with_card = resolve("07-carton-with-options.odl")
    without = resolve("07-carton-with-options.odl", with_card="false", tuck="toothed")
    assert [p["name"] for p in with_card["pieces"]] == ["carton", "card"]
    assert [p["name"] for p in without["pieces"]] == ["carton"]
    assert without["valid"]


def test_range_and_requirements_are_errors():
    r = resolve("02-tuck-end-carton.odl", L="500mm")
    assert not r["valid"] and r["diagnostics"][0]["code"] == "E201"
    r = resolve("02-tuck-end-carton.odl", vents=6, L="40mm")
    assert not r["valid"] and r["diagnostics"][0]["code"] == "E202"


def test_unknown_name_is_reported_with_position():
    src = "odl 0.5\ndesign d {\n  panel a = rect(L, 10mm)\n}\n"
    r = odl_lang.resolve(src)
    d = r["diagnostics"][0]
    assert not r["valid"] and d["code"] == "E200" and d["line"] == 3


def test_failed_check_keeps_the_geometry():
    src = ("odl 0.5\ndesign d {\n  panel a = rect(10mm, 10mm)\n"
           "  check a.width == 20mm \"twenty wide\"\n}\n")
    r = odl_lang.resolve(src)
    assert not r["valid"] and r["diagnostics"][0]["code"] == "E250"
    assert r["pieces"][0]["panels"][0]["area"] == pytest.approx(100.0)


def test_hole_and_notch():
    src = """odl 0.5
design d {
  panel a = rect(100mm, 50mm)
  draw cut hole in a = circle(10mm) at (50mm, 25mm)
  draw cut notch in a = circle(10mm) at (50mm, 50mm)
}
"""
    r = odl_lang.resolve(src)
    assert r["valid"], r["diagnostics"]
    p = r["pieces"][0]["panels"][0]
    assert len(p["holes"]) == 1
    assert any(s["type"] == "arc" for s in p["outline"])
    import math
    assert p["area"] == pytest.approx(5000 - math.pi * 25 - math.pi * 25 / 2, rel=1e-3)


def test_every_line_is_written_once():
    from odl_lang.tooling import tooling_of_piece
    r = resolve("00-sleeve.odl")
    items = tooling_of_piece(r["pieces"][0])
    creases = [s for k, s in items if k == "crease"]
    assert len(creases) == 4          # four hinges, none repeated as an outline segment


def test_invalid_dieline_is_refused_by_the_dxf_writer():
    src = "odl 0.5\ndesign d {\n  panel a = rect(10mm, 10mm)\n  check a.width == 20mm\n}\n"
    with pytest.raises(ValueError):
        odl_lang.odl_to_dxf(src)
    assert "EOF" in odl_lang.odl_to_dxf(src, force=True)


def test_cli_dxf_and_resolve(tmp_path, capsys):
    out = tmp_path / "sleeve.dxf"
    assert main(["dxf", str(ROOT / "examples" / "00-sleeve.odl"), "-p", "L=120mm", "-o", str(out)]) == 0
    assert out.read_text().rstrip().endswith("EOF")
    assert main(["resolve", str(ROOT / "examples" / "00-sleeve.odl")]) == 0
    assert json.loads(capsys.readouterr().out)["valid"] is True


DRAWN = """odl 0.5
design d {
  material board = folding_carton { caliper: 0mm }
  param H1: length = 60mm in 20mm..400mm "Wall height"
  param H2: length = 40mm in 0mm..50mm drawn at min(H2, H1) "Flap height"
  param style: enum(plain, lock) = lock drawn at if H1 < 50mm then plain else style
  panel wall = rect(100mm, H1)
  panel flap: flap = extend(H2) on wall.top
  output flap_h = flap.height
}
"""


def test_drawn_value_drives_the_geometry_and_warns():
    r = odl_lang.resolve(DRAWN, {"H1": "30mm", "H2": "45mm"})
    assert r["valid"]
    h2 = r["design"]["parameters"]["H2"]
    assert (h2["value"], h2["drawn"]) == (45.0, 30.0)
    assert r["design"]["parameters"]["style"]["drawn"] == "plain"
    assert outputs(r)["flap_h"] == pytest.approx(30.0)
    assert sorted(d["code"] for d in r["diagnostics"]) == ["W201", "W201"]


def test_drawn_value_equal_to_the_given_one_is_recorded_without_warning():
    r = odl_lang.resolve(DRAWN)
    assert r["design"]["parameters"]["H2"]["drawn"] == 40.0 and r["diagnostics"] == []


def test_drawn_value_outside_the_range_is_an_error():
    r = odl_lang.resolve(DRAWN.replace("min(H2, H1)", "max(H2, H1)"), {"H1": "100mm"})
    assert not r["valid"] and r["diagnostics"][0]["code"] == "E201"


def test_drawn_dieline_matches_the_schema():
    jsonschema = pytest.importorskip("jsonschema")
    r = odl_lang.resolve(DRAWN, {"H1": "30mm"})
    assert not list(jsonschema.Draft202012Validator(SCHEMA).iter_errors(r))


def test_caliper_below_zero_is_an_error():
    r = odl_lang.resolve(DRAWN.replace("caliper: 0mm", "caliper: -1mm"))
    assert not r["valid"] and r["diagnostics"][0]["code"] == "E201"
    r = odl_lang.resolve(DRAWN, materials={"board": {"caliper": -0.5}})
    assert not r["valid"] and r["diagnostics"][0]["code"] == "E201"


def test_an_override_outside_the_range_still_lists_every_parameter():
    source = (ROOT / "examples" / "02-tuck-end-carton.odl").read_text(encoding="utf-8")
    result = odl_lang.resolve(source, {"L": "1mm", "W": "50mm"})
    assert not result["valid"] and result["pieces"] == []
    assert [d["code"] for d in result["diagnostics"]] == ["E201"]
    params = result["design"]["parameters"]
    assert params["L"]["value"] == 80 and params["W"]["value"] == 50 and "H" in params
