"""Regression checks for the benchmark and its negative controls."""

import json
from pathlib import Path

import pytest

from bench import groups, svg, verify_svg
from score import grade
from tasks import cases, prompts, sources


def test_balanced_and_distinct():
    rows = list(prompts())
    assert len({(row["id"], row["format"]) for row in rows}) == len(rows) == 400
    assert len({row["prompt"] for row in rows}) == 400


@pytest.mark.parametrize("name,args", list(cases())[:5])
def test_edit(name, args):
    length, width, height, sides = args
    goal = (length + 10, width, height, sides)
    for fmt, answer in sources(*goal).items():
        assert grade(fmt, answer, goal) == "correct"
        assert grade(fmt, answer, args) == "wrong geometry"
        assert grade(fmt, "", goal).startswith("invalid")
    assert grade("python", "import os", goal).startswith("invalid")
    assert grade("dxf", sources(*goal)["dxf"].replace("CUT", "CREASE", 1), goal) == "wrong geometry"


def test_corrupted_preview():
    data = groups(sources(*next(cases())[1])["dxf"])
    drawing = svg(data)
    verify_svg(drawing, data)
    with pytest.raises(ValueError):
        verify_svg(drawing.replace('id="CUT"', 'id="CREASE"'), data)


def test_recorded_coverage():
    directory = Path(__file__).parent
    for name, count in (("first", 20), ("retry", 20), ("overrides", 100)):
        rows = [json.loads(s) for s in (directory / (name + ".jsonl")).read_text().splitlines()]
        assert len(rows) == len({(r["id"], r["format"]) for r in rows}) == count
        assert all(r["input"] > 0 and r["output"] > 0 and r["seconds"] > 0 for r in rows)
