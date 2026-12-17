"""Annotation placement and number formatting (7.2, 11.3)."""
import io
import json
from pathlib import Path

import pytest

import odl_lang


def resolve(body, version="0.6"):
    return odl_lang.resolve(f"odl {version}\ndesign tab {{\n panel flap = rect(8mm, 38.1mm)\n{body}\n}}")


def texts(result):
    assert result["valid"], result["diagnostics"]
    ezdxf = pytest.importorskip("ezdxf")
    doc = ezdxf.read(io.StringIO(odl_lang.to_dxf(result)))
    return [e.dxf for e in doc.modelspace().query("TEXT")]


@pytest.mark.parametrize("align,code", [("bottom", 0), ("middle", 2), ("top", 3)])
def test_cap_height_in_placed_frame(align, code):
    r = resolve(f'''let {align} = 10mm
        text note = "GLUE" at (4mm, 19mm) rotate 90deg mirrored {{
          height: 3mm, anchor: end, valign: {align}
        }}''')
    item, = texts(r)
    note, = r["pieces"][0]["texts"]
    assert note["valign"] == align and note["mirrored"] is True
    assert item.halign == 2 and item.get("valign", 0) == code
    assert item.text_generation_flag == 2
    assert item.rotation == pytest.approx(90)
    assert tuple(item.align_point) == (4, 19, 0)


@pytest.mark.parametrize("distance,options,expected", [
    ("25.4", 'unit: "in", decimals: 2', "1.00 in"),
    ("38.1", 'unit: "in", decimals: 2', "1.50 in"),
    ("12.5", "decimals: 0", "13"),
    ("1.005", "decimals: 2", "1.01"),
    ("25.4", 'unit: "pt", decimals: 9', "72.000000000 pt"),
    ("25", 'unit: "cm"', "2.5 cm"),
    ("25", 'unit: "mm", decimals: 1', "25.0 mm"),
    ("250", 'unit: "m", decimals: 2', "0.25 m"),
    ("20", 'label: "W" [fr: "Largeur"], decimals: 1', "W"),
])
def test_dimension_from_rounded_endpoints(distance, options, expected):
    r = resolve(f'dimension span = (0mm, 0mm) to ({distance}mm, 7mm) {{ along: x, {options} }}')
    dim, = texts(r)
    assert dim.text == expected
    d, = r["pieces"][0]["dimensions"]
    assert d["to"] == [float(distance), 7]
    assert ("label" in d) == ("label" in options)
    assert ("unit" in d) == ("unit" in options)
    assert ("decimals" in d) == ("decimals" in options)
    schema = Path(__file__).resolve().parents[2] / "schema" / "odl-resolved.schema.json"
    pytest.importorskip("jsonschema").validate(r, json.loads(schema.read_text()))


@pytest.mark.parametrize("setting,code", [
    ("valign: left", "E203"), ('valign: "top"', "E203"),
    ("decimals: 1.5", "E203"), ("decimals: 2mm", "E203"),
    ("decimals: -1", "E210"), ("decimals: 10", "E210"),
    ("unit: mm", "E203"), ('unit: "deg"', "E203"),
])
def test_invalid_settings_even_with_literal_label(setting, code):
    stmt = 'text note = "X" {' if setting.startswith("valign") else (
        'dimension span = (0mm,0mm) to (1mm,0mm) { label: "X", ')
    r = resolve(stmt + setting + " }")
    assert not r["valid"]
    assert r["diagnostics"][0]["code"] == code


def test_legacy_label_and_unspecified_settings():
    body = 'dimension span = (0mm,0mm) to (3mm,4mm) { label: "L" }'
    assert texts(resolve(body, "0.5"))[0].text == "L 5"
    assert texts(resolve(body))[0].text == "L"
    r = resolve('text note = "X" at (4mm, 10mm) { x_valign: top }')
    note, = r["pieces"][0]["texts"]
    assert "valign" not in note and note["attributes"]["x_valign"] == "top"


def test_mirror_carries_the_local_anchor_through_a_group():
    r = resolve('''
        group notes { text a = "GLUE" at (2mm, 5mm) rotate 30deg { valign: top } }
        mirror reflected: notes about axis((4mm, 0mm), 90deg)
    ''')
    original, reflected = texts(r)
    assert tuple(original.align_point) == (2, 5, 0)
    assert tuple(reflected.align_point) == (6, 5, 0)
    assert reflected.rotation == pytest.approx(-30)
    assert reflected.text_generation_flag == 2
    assert original.valign == reflected.valign == 3


def test_format_survives_json_and_resizing_without_changing_tooling():
    src = '''odl 0.6
    design tab {
      param W: length = 25.4mm
      panel p = rect(8mm, W)
      dimension span = (0mm, 0mm) to (0mm, W) { unit: "in", decimals: 2 }
    }'''
    for width, shown in [(25.4, "1.00 in"), (38.1, "1.50 in")]:
        r = json.loads(json.dumps(odl_lang.resolve(src, {"W": width})))
        assert texts(r)[0].text == shown
        plain = odl_lang.resolve(src.replace('{ unit: "in", decimals: 2 }', ''), {"W": width})
        assert odl_lang.to_dxf(r, annotations=False) == odl_lang.to_dxf(plain, annotations=False)
        assert r["pieces"][0]["panels"] == plain["pieces"][0]["panels"]
