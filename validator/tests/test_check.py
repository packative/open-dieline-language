from pathlib import Path

import pytest

import odl_lang
from odl_lang.cli import main

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = sorted((ROOT / "examples").glob("*.odl"))
INVALID = sorted((ROOT / "tests" / "invalid").glob("*.odl"))


def test_package_grammar_is_the_normative_file():
    assert odl_lang.grammar_text() == (ROOT / "grammar" / "odl.lark").read_text(encoding="utf-8")


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_examples_are_valid(path):
    assert odl_lang.check(path.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("path", INVALID, ids=lambda p: p.name)
def test_invalid_samples_are_rejected(path):
    problems = odl_lang.check(path.read_text(encoding="utf-8"))
    assert problems and problems[0].code in ("E100", "E101")


def test_syntax_error_has_position_and_expectations():
    (problem,) = odl_lang.check("odl 0.5\ndesign d {\n  panel a = rect(10mm, 10mm\n}\n")
    assert problem.code == "E100" and problem.line == 4 and problem.expected


def test_reserved_word_as_name_is_a_syntax_error():
    (problem,) = odl_lang.check("odl 0.5\ndesign d { panel fold = rect(1mm, 1mm) }")
    assert problem.code == "E100" and "fold" in problem.message


def test_version_line():
    assert odl_lang.check("odl 0.5\n") == []
    assert odl_lang.check("odl 0.2\n") == []                       # an earlier minor version is read
    assert odl_lang.check("odl 0.9\n")[0].code == "E101"           # a later one is not
    assert odl_lang.check("odl 1.0\n")[0].code == "E101"
    assert odl_lang.check("odl 0.3mm\n")[0].code == "E101"
    assert odl_lang.check("design d { }")[0].code == "E100"        # no version line at all


def test_reserved_words_match_the_specification():
    text = (ROOT / "docs" / "spec" / "01-lexical-structure.md").read_text(encoding="utf-8")
    block = text.split("## 1.6 Reserved words", 1)[1].split("```", 2)[1]
    assert sorted(block.split()) == list(odl_lang.reserved_words())


def test_cli(tmp_path, capsys):
    good, bad = tmp_path / "good.odl", tmp_path / "bad.odl"
    good.write_text("odl 0.5\ndesign d { panel a = rect(1mm, 1mm) }\n")
    bad.write_text("odl 0.5\ndesign d { panel = }\n")
    assert main(["check", str(good)]) == 0
    assert main(["check", str(good), str(bad)]) == 1
    assert "E100" in capsys.readouterr().out


def test_blocks_in_a_path():
    src = """odl 0.5
design d {
  param tuck: bool = true
  param n: int = 3
  panel p = path {
    move (0mm, 0mm)
    line to (40mm, 0mm)
    if tuck {
      line to (40mm, 30mm) fillet 2mm
    } else if n > 2 {
      line to (42mm, 30mm)
    } else {
      line to (44mm, 30mm)
    }
    for i in 1..n {
      line to (40mm - i * 10mm, 30mm + i * 2mm) as tread[i]
    }
    line to (0mm, 30mm)
    close
  }
}
"""
    assert odl_lang.check(src) == []


def test_a_piece_in_a_condition():
    src = """odl 0.5
design d {
  param with_lid: bool = true
  piece tray { panel base = rect(100mm, 60mm) }
  if with_lid {
    piece lid { panel top = rect(102mm, 62mm) }
  } else {
    piece band { panel strip = rect(300mm, 20mm) }
  }
  folding packed {
    if with_lid { fit lid sits_on tray }
  }
}
"""
    assert odl_lang.check(src) == []


def test_version_line_of_the_previous_draft_is_accepted():
    assert odl_lang.check("odl 0.4\ndesign d { panel a = rect(1mm, 1mm) }\n") == []
    assert odl_lang.check("odl 0.3\ndesign d { panel a = rect(1mm, 1mm) }\n") == []
    assert odl_lang.check("odl 0.5\n") == []
    assert odl_lang.check("odl 0.6\n") == []
    assert odl_lang.check("odl 0.7\n")[0].code == "E101"


def test_a_curved_hinge_of_several_segments():
    src = """odl 0.5
design d {
  param W: length = 120mm
  let crease = path {
    move (0mm, 0mm)
    arc to (22mm, -12mm) radius 45mm ccw
    arc to (W - 22mm, -12mm) radius 363mm ccw
    arc to (W, 0mm) radius 45mm ccw
  }
  panel base = path { move (0mm, 0mm) follow crease line to (W, 80mm) line to (0mm, 80mm) close }
  panel front = path { move (W, 0mm) follow crease reversed line to (0mm, -30mm) line to (W, -30mm) close }
  hinge front_fold: base ~ front along crease as crease
  folding erect { base: base  step { fold front_fold to 80deg } }
}
"""
    assert odl_lang.check(src) == []


def test_a_wrap():
    src = """odl 0.5
design rigid_lid {
  param L: length = 200mm
  param with_cover: bool = true
  material stock = board { caliper: 2mm }
  piece board {
    panel top = rect(L, 120mm)
    panel front: wall = extend(30mm) on top.bottom as score
  }
  if with_cover {
    wrap cover on board {
      face: outside
      turn_in: 15mm
      corner: mitre
      edges: [front.bottom, top.top]
      draw cut thumb in front = circle(18mm) at front.center
    }
  }
  folding made { base: board.top  step { fold board.front to 90deg } }
}
"""
    assert odl_lang.check(src) == []
    assert "wrap" in odl_lang.reserved_words()


def test_free_values_and_relations():
    src = """odl 0.5
design tab_lock {
  param L: length = 100mm
  param tab_w: length = 20mm
  panel base = rect(L, 60mm)
  panel wall_a: wall = extend(40mm) on base.bottom
  panel tab: lock = extend(8mm) on wall_a.right
  free slot_x: length = L - 2mm in L - 10mm..L "Slot position"
  free lean: angle = 0deg in -5deg..5deg
  draw cut slot in base = path { move (slot_x, 10mm) line to (slot_x, 10mm + tab_w) }
  folding erect { base: base  step { fold wall_a, tab to 90deg } }
  relate mate(tab, slot) in erect "The tab meets the slot"
  relate align(slot.start, tab.center, axis: y)
  relate symmetric(wall_a, wall_a, about: axis(base.center, 90deg))
  relate clearance(tab, base) >= 0.5mm in erect
  relate slot_x <= L - 1mm
}
"""
    assert odl_lang.check(src) == []
    assert {"free", "relate"} <= set(odl_lang.reserved_words())


def test_a_wrap_needs_no_material():
    src = """odl 0.5
design d {
  material stock = board { caliper: 2mm }
  piece base { panel top = rect(100mm, 60mm) }
  wrap cover on base { turn_in: 15mm }
}
"""
    assert odl_lang.check(src) == []


def test_merge():
    src = """odl 0.5
component half(L: length, H1: length) {
  panel wall: wall = rect(L, H1)
  panel flap: flap = extend(20mm) on wall.bottom
  export wall, flap
}
design d {
  use lower: half(100mm, 40mm) at (0mm, -40mm)
  use upper: half(100mm, 40mm) at (0mm, 40mm) rotate 180deg mirrored
  merge front: wall from lower.wall, upper.wall
  merge seam from lower.flap, upper.flap { x_note: "two" }
  group g { merge m from a, b, c }
}
"""
    assert odl_lang.check(src) == []
    assert "merge" in odl_lang.reserved_words()
    assert odl_lang.check("odl 0.5\ndesign d { merge m from a }")[0].code == "E100"


def test_a_design_used_as_a_component():
    src = """odl 0.5
import "tray.odl" as trays
design box {
  piece base_blank { use b: trays.tray(L: 300mm, W: 200mm, H: 120mm) }
  piece lid_blank { use l: trays.tray(L: trays.tray.defaults.L + 6mm, W: 206mm, H: 40mm) }
}
"""
    assert odl_lang.check(src) == []


def test_drawn_values():
    src = """odl 0.5
design folder {
  param H1: length = 60mm in 20mm..400mm "Wall height"
  param H2: length = 40mm in 0mm..* drawn at min(H2, H1) "Flap height" { group: "Size" }
  param R: length = 5mm drawn at min(R, H1 / 2 - 3mm)
  param style: enum(plain, lock) = lock drawn at if H1 < 30mm then plain else style
  material board = carton { caliper: 0mm }
  require board.caliper >= 0mm
  panel wall: wall = rect(120mm, H1)
  panel flap: flap = extend(H2) on wall.top
}
"""
    assert odl_lang.check(src) == []
    assert "drawn" in odl_lang.reserved_words()
    assert odl_lang.check("odl 0.5\ndesign d { param drawn: length = 1mm }")[0].code == "E100"
    assert odl_lang.check("odl 0.5\ndesign d { param A: length = 1mm drawn at A in 0mm..* }")[0].code == "E100"
