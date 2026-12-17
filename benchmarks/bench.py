"""Count complete files and check the typed geometry of each representation."""

import csv
import io
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import ezdxf
import odl_lang
import tiktoken
from defusedxml import ElementTree
from svgpathtools import parse_path

ROOT = Path(__file__).resolve().parents[1]
ENCODINGS = ("o200k_base", "cl100k_base")


def number(x):
    return f"{x:.7f}".rstrip("0").rstrip(".") if abs(x) >= 0.00000005 else "0"


def groups(text):
    result = defaultdict(list)
    for entity in ezdxf.read(io.StringIO(text)).modelspace():
        layer = entity.dxf.layer
        if entity.dxftype() == "LINE":
            a, b = entity.dxf.start, entity.dxf.end
            result[layer].append((complex(a.x, -a.y), complex(b.x, -b.y), 0, 0))
        elif entity.dxftype() in {"ARC", "CIRCLE"}:
            c, r = entity.dxf.center, entity.dxf.radius
            start, end = (
                (entity.dxf.start_angle, entity.dxf.end_angle) if entity.dxftype() == "ARC" else (0, 360)
            )
            sweep = (end - start) % 360 or 360
            # Split at most every 120 degrees to avoid an ambiguous diameter.
            count = math.ceil(sweep / 120)
            step = math.radians(sweep / count)
            for i in range(count):
                angle = math.radians(start) + step * i

                def point(t, c=c, r=r):
                    return complex(c.x + r * math.cos(t), -c.y - r * math.sin(t))

                result[layer].append((point(angle), point(angle + step), r, point(angle + step / 2)))
        else:
            raise ValueError(entity.dxftype())
    return result


def svg(data):
    paths = []
    for layer, segments in data.items():
        chunks = []
        last = None
        for a, b, r, mid in segments:
            if a != last:
                chunks.append(f"M{number(a.real)} {number(a.imag)}")
            if r:
                chunks.append(f"A{number(r)} {number(r)} 0 0 0 {number(b.real)} {number(b.imag)}")
            elif a.real == b.real:
                chunks.append("V" + number(b.imag))
            elif a.imag == b.imag:
                chunks.append("H" + number(b.real))
            else:
                chunks.append(f"L{number(b.real)} {number(b.imag)}")
            last = b
        paths.append(f'<path id="{layer}" d="{"".join(chunks)}"/>')
    # Use true curve extrema for the viewport.
    boxes = [parse_path(ElementTree.fromstring(p).attrib["d"]).bbox() for p in paths]
    x, y = min(b[0] for b in boxes) - 1, min(b[2] for b in boxes) - 1
    box = " ".join(map(number, [x, y, max(b[1] for b in boxes) - x + 1, max(b[3] for b in boxes) - y + 1]))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" fill="none" stroke="black">'
        + "".join(paths)
        + "</svg>"
    )


def verify_svg(text, data):
    root = ElementTree.fromstring(text)
    if [p.attrib["id"] for p in root] != list(data):
        raise ValueError("layer mismatch")
    for path in root:
        actual = parse_path(path.attrib["d"])
        for segment, (a, b, r, mid) in zip(actual, data[path.attrib["id"]], strict=True):
            if (
                max(
                    abs(segment.start - a),
                    abs(segment.end - b),
                    abs(segment.point(0.5) - (mid if r else (a + b) / 2)),
                )
                > 0.001
            ):
                raise ValueError("geometry mismatch")


def variants():
    for path in sorted((ROOT / "examples").glob("*.odl")):
        source = path.read_text(encoding="utf-8")
        params = odl_lang.resolve(source)["design"].get("parameters", {})
        if not params:
            continue
        key = next(iter(params))
        for delta in range(10):
            size = int(params[key]["value"]) + delta
            edited, n = re.subn(rf"(param {key}: length = )\d+mm", rf"\g<1>{size}mm", source)
            if n != 1:
                raise ValueError(path)
            result = odl_lang.resolve(edited)
            if not result["valid"] or result["design"]["parameters"][key]["value"] != size:
                raise ValueError((path, size, result["diagnostics"]))
            dxf = odl_lang.to_dxf(result, annotations=False)
            cached = odl_lang.resolve(source, {key: size})
            if not cached["valid"] or odl_lang.to_dxf(cached, annotations=False) != dxf:
                raise ValueError("cached program and resized source differ")
            data = groups(dxf)
            drawing = svg(data)
            verify_svg(drawing, data)
            stripped = [s.strip() for s in dxf.splitlines()]
            minimal = "0\nSECTION\n2\n" + "\n".join(stripped[stripped.index("ENTITIES") :]) + "\n"
            if groups(minimal) != data:
                raise ValueError("entity mismatch")
            yield path.stem, key, size, {"odl": edited, "dxf": dxf, "entities": minimal, "svg": drawing}


def measure(out):
    enc = {name: tiktoken.get_encoding(name) for name in ENCODINGS}
    rows = []
    for family, key, size, files in variants():
        row = {"family": family, "parameter": key, "mm": size}
        for fmt, text in files.items():
            row[fmt + "_bytes"] = len(text.encode())
            for name, tokenizer in enc.items():
                row[fmt + "_" + name] = len(tokenizer.encode_ordinary(text))
        # One program at its default size, followed by nine override messages.
        override = json.dumps({key: size}, separators=(",", ":"))
        for name, tokenizer in enc.items():
            row["reuse_" + name] = (
                row["odl_" + name]
                if not rows or rows[-1]["family"] != family
                else len(tokenizer.encode_ordinary(override))
            )
        rows.append(row)
    if len(rows) != 100:
        raise ValueError("review corpus change")
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for metric in ("bytes", *ENCODINGS):
        totals = {fmt: sum(row[fmt + "_" + metric] for row in rows) for fmt in files}
        print(metric, totals)
        if metric != "bytes":
            print("cached source plus overrides", sum(r["reuse_" + metric] for r in rows))
        for fmt, total in totals.items():
            if fmt != "odl":
                wins = sum(row["odl_" + metric] < row[fmt + "_" + metric] for row in rows)
                print(fmt, "reduction %.2f%%" % (100 * (1 - totals["odl"] / total)), "wins", wins)


if __name__ == "__main__":
    measure(sys.argv[1])
