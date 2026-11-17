"""Every example resolves, is valid at its defaults, and matches the schema."""
import json

import pytest

import odl
from conftest import EXAMPLES, errors
from schema_check import validate


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_example_is_valid_at_defaults(path):
    result = odl.resolve(path.read_text(encoding="utf-8"))
    assert result["diagnostics"] == [] or not errors(result), result["diagnostics"]
    assert result["valid"] is True
    assert result["pieces"] and all(p["panels"] for p in result["pieces"])


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_example_matches_schema(path, schema):
    result = odl.resolve(path.read_text(encoding="utf-8"))
    json.dumps(result)                       # plain JSON, no special floats
    assert validate(result, schema) == []
    try:
        import jsonschema
    except ImportError:
        return
    jsonschema.validate(result, schema)


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_example_joins_are_verified(path):
    result = odl.resolve(path.read_text(encoding="utf-8"))
    for folding in result["foldings"]:
        for join in folding["joins"]:
            assert join.get("verified") is True, (folding["name"], join)


def test_invalid_result_matches_schema(schema):
    result = odl.resolve("odl 0.3\ndesign d { panel p = rect(q, 1mm) }")
    assert result["valid"] is False
    assert validate(result, schema) == []
    result = odl.resolve("not odl at all")
    assert result["valid"] is False and result["pieces"] == []
    assert validate(result, schema) == []


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_svg_is_written(path):
    svg = odl.to_svg(odl.resolve(path.read_text(encoding="utf-8")))
    assert svg.startswith("<svg") and "#dc2626" in svg and "#2f6bff" in svg
    import xml.dom.minidom
    xml.dom.minidom.parseString(svg)
