#!/usr/bin/env python3
"""Draw the figures of the documentation from the example programs.

Each example is evaluated by the reference processor at its default parameter values;
the drawing is the processor's SVG with panel names added and the site's colours.

Usage: python tools/build_figures.py
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "processor"))

import odl  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402
from shapely.ops import polylabel  # noqa: E402

OUT = ROOT / "docs" / "assets" / "figures"
FILL, LABEL = "#f5f0ff", "#5b03af"


def _ring(segments):
    """Outline points; arcs are sampled so that round shapes keep their area."""
    points = []
    for s in segments:
        points.append(tuple(s["from"]))
        if s["type"] == "arc":
            cx, cy = s["center"]
            a0 = math.atan2(s["from"][1] - cy, s["from"][0] - cx)
            a1 = math.atan2(s["to"][1] - cy, s["to"][0] - cx)
            if s["ccw"] and a1 <= a0:
                a1 += 2 * math.pi
            if not s["ccw"] and a1 >= a0:
                a1 -= 2 * math.pi
            r = math.hypot(s["from"][0] - cx, s["from"][1] - cy)
            points += [(cx + r * math.cos(a0 + (a1 - a0) * k / 12), cy + r * math.sin(a0 + (a1 - a0) * k / 12)) for k in range(1, 12)]
    return points


def _label(panel, cap):
    try:
        poly = Polygon(_ring(panel["outline"]), [_ring(h) for h in panel.get("holes", []) if len(h) >= 3]).buffer(0)
    except Exception:
        return ""
    if poly.is_empty:
        return ""
    if poly.geom_type != "Polygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    x0, y0, x1, y1 = poly.bounds
    w, h = x1 - x0, y1 - y0
    c = poly.centroid
    if not poly.buffer(-min(w, h) * 0.2).contains(c):
        c = polylabel(poly, tolerance=0.5)
    name = panel["name"]
    n = max(len(name), 1)
    size, turn = min(cap, w * 0.85 / (0.55 * n), h * 0.5), ""
    upright = min(cap, h * 0.85 / (0.55 * n), w * 0.55)
    if upright > size * 1.25:
        size, turn = upright, " rotate(-90)"
    return (f'<text transform="translate({c.x:.2f} {c.y:.2f}) scale(1 -1){turn}" font-size="{size:.2f}" '
            f'text-anchor="middle" dominant-baseline="central" fill="{LABEL}">{name}</text>')


def figure(path: Path) -> str:
    result = odl.resolve(path.read_text(encoding="utf-8"), filename=str(path))
    if not result["valid"]:
        raise SystemExit(f"{path.name}: not valid: {result['diagnostics']}")
    svg = odl.to_svg(result)
    width = float(re.search(r'viewBox="0 0 ([\d.]+)', svg).group(1))
    stroke = round(width / 520, 2)
    svg = svg.replace('fill="#f8fafc"', f'fill="{FILL}"')
    svg = re.sub(r'stroke-width="0\.35"', f'stroke-width="{stroke}"', svg)
    svg = re.sub(r'<svg ([^>]*?)width="[^"]*" height="[^"]*" ', r'<svg \1', svg, count=1)
    svg = svg.replace("<svg ", '<svg role="img" font-family="Pretendard Variable, Pretendard, system-ui, sans-serif" ', 1)
    svg = re.sub(r'<rect width="[\d.]+" height="[\d.]+" fill="#ffffff"/>\n', "", svg, count=1)
    parts = svg.split("</g>")
    for i, piece in enumerate(p for p in result["pieces"] if p.get("bbox")):
        labels = "\n".join(filter(None, (_label(pan, width / 42) for pan in piece["panels"])))
        parts[i] += labels + "\n"
    return "</g>".join(parts)


def main() -> int:
    for path in sorted((ROOT / "examples").glob("*.odl")):
        number = path.name[:2]
        target = OUT / f"example-{number}-flat.svg"
        target.write_text(figure(path), encoding="utf-8")
        print(f"wrote {target.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
