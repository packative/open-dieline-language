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
    (problem,) = odl_lang.check("odl 0.3\ndesign d {\n  panel a = rect(10mm, 10mm\n}\n")
    assert problem.code == "E100" and problem.line == 4 and problem.expected


def test_reserved_word_as_name_is_a_syntax_error():
    (problem,) = odl_lang.check("odl 0.3\ndesign d { panel fold = rect(1mm, 1mm) }")
    assert problem.code == "E100" and "fold" in problem.message


def test_version_line():
    assert odl_lang.check("odl 0.3\n") == []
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
    good.write_text("odl 0.3\ndesign d { panel a = rect(1mm, 1mm) }\n")
    bad.write_text("odl 0.3\ndesign d { panel = }\n")
    assert main(["check", str(good)]) == 0
    assert main(["check", str(good), str(bad)]) == 1
    assert "E100" in capsys.readouterr().out
