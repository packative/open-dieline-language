"""Disjoint test sizes for the flat panel edit track. Coordinates in mm."""

from collections import Counter
from itertools import pairwise

SHAPES = ["top", "left right", "top bottom", "top left right", "top bottom left right"]
FORMATS = ["odl", "python", "svg", "dxf"]


def cases():
    for i in range(20):
        for j, sides in enumerate(SHAPES):
            yield f"edit-{i:02}-{j}", (100 + i * 3, 60 + i, 20 + i % 4, sides)


def edges(rectangles):
    counts = Counter()
    for x, y, w, h in rectangles:
        corners = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
        for a, b in pairwise(corners):
            counts[tuple(sorted((a, b)))] += 1
    return [("CUT" if count == 1 else "CREASE", *a, *b) for (a, b), count in counts.items()]


def target(l, w, h, sides):
    panels = {"top": (0, w, l, h), "bottom": (0, -h, l, h), "left": (-h, 0, h, w), "right": (l, 0, h, w)}
    return edges([(0, 0, l, w)] + [panels[s] for s in sides.split()])


def sources(l, w, h, sides):
    offsets = {"top": "0,W,L,H", "bottom": "0,-H,L,H", "left": "-H,0,H,W", "right": "L,0,H,W"}
    params = "".join(f"param {k}: length = {v}mm\n" for k, v in zip("LWH", (l, w, h)))
    panels = "".join(f"panel p{i}: wall = extend(H) on a.{s}\n" for i, s in enumerate(sides.split()))
    odl = f"odl 0.6\ndesign tray {{\n{params}panel a: base = rect(L,W)\n{panels}}}\n"
    py = f"L={l}\nW={w}\nH={h}\nrect(0,0,L,W)\n"
    py += "".join(f"rect({offsets[s]})\n" for s in sides.split())
    lines = target(l, w, h, sides)
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" fill="none" stroke="black" '
        f'viewBox="{-h} {-w - h} {l + 2 * h} {w + 2 * h}">\n'
    )
    for kind in ("CUT", "CREASE"):
        d = "".join(f"M{x} {-y}L{u} {-v}" for k, x, y, u, v in lines if k == kind)
        svg += f'<path id="{kind}" d="{d}"/>\n'
    dxf = "0\nSECTION\n2\nENTITIES\n"
    for k, x, y, u, v in lines:
        dxf += f"0\nLINE\n8\n{k}\n10\n{x}\n20\n{y}\n11\n{u}\n21\n{v}\n"
    return {"odl": odl, "python": py, "svg": svg + "</svg>\n", "dxf": dxf + "0\nENDSEC\n0\nEOF\n"}


def prompts(retry=False):
    for name, args in cases():
        l, w, h, sides = args
        for fmt, source in sources(*args).items():
            prompt = (
                f"Edit this {fmt} dieline. The base is {l} by {w} mm with {h} mm walls "
                f"on these edges: {sides}. Change the base length along x from {l} to "
                f"{l + 10} mm. Keep the origin, wall heights, cuts and creases. "
                "Update all dependent coordinates and the viewBox if present. "
                "Return the complete file only. Preserve the exact syntax. No Markdown.\n" + source
            )
            if retry:
                prompt = (
                    source + f"\nThe previous answer failed the geometry check. "
                    f"Replace base length {l} with {l + 10} in the file above. "
                    f"Every x coordinate on the right base edge must be {l + 10}. "
                    f"Keep the other dimensions. Return only the corrected {fmt} file."
                )
            yield {"id": name, "format": fmt, "prompt": prompt}


if __name__ == "__main__":
    import json
    import sys

    for row in prompts("--retry" in sys.argv):
        print(json.dumps(row))
