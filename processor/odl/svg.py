"""A flat drawing of a resolved dieline as SVG."""
from __future__ import annotations

import math
from xml.sax.saxutils import escape

CUT = "#dc2626"
FOLD = "#2f6bff"
PERF = "#f97316"
NOTE = "#6b7280"
GAP = 20.0
MARGIN = 10.0


def _style(kind):
    name = (kind or {}).get("name", "cut")
    klass = (kind or {}).get("class", "tooling")
    args = (kind or {}).get("args", {})
    if name == "cut" or (name.startswith("x_") and args.get("action") == "cutting"):
        return CUT, None
    if name in ("perf", "perf_crease"):
        return PERF, "3 1.5"
    if name in ("crease", "score", "half_cut") or (name.startswith("x_") and args.get("fold")):
        return FOLD, "4 2"
    if name == "kiss_cut":
        return CUT, "1 1"
    if klass == "tooling":
        return FOLD, "1.5 1.5"
    return NOTE, "2 2" if klass == "annotation" else None


def _n(v):
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _d(segs, close=False):
    out, cur = [], None
    for s in segs:
        a, b = s["from"], s["to"]
        if cur is None or abs(cur[0] - a[0]) > 1e-6 or abs(cur[1] - a[1]) > 1e-6:
            out.append(f"M{_n(a[0])} {_n(a[1])}")
        if s["type"] == "line":
            out.append(f"L{_n(b[0])} {_n(b[1])}")
        elif s["type"] == "arc":
            c = s["center"]
            r = math.hypot(a[0] - c[0], a[1] - c[1])
            a0 = math.atan2(a[1] - c[1], a[0] - c[0])
            a1 = math.atan2(b[1] - c[1], b[0] - c[0])
            sweep = ((a1 - a0) if s["ccw"] else (a0 - a1)) % (2 * math.pi)
            large = 1 if sweep > math.pi else 0
            out.append(f"A{_n(r)} {_n(r)} 0 {large} {1 if s['ccw'] else 0} {_n(b[0])} {_n(b[1])}")
        else:
            out.append(f"C{_n(s['c1'][0])} {_n(s['c1'][1])} {_n(s['c2'][0])} {_n(s['c2'][1])} {_n(b[0])} {_n(b[1])}")
        cur = b
    if close:
        out.append("Z")
    return " ".join(out)


def _path(segs, kind, close=False, width=0.35):
    color, dash = _style(kind)
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<path d="{_d(segs, close)}" fill="none" stroke="{color}" stroke-width="{width}"{extra}/>'


def to_svg(result):
    """Draw every piece side by side. The y axis of the piece frame points up."""
    pieces = [p for p in result.get("pieces", []) if p.get("bbox")]
    x = MARGIN
    height = max([p["bbox"][3] - p["bbox"][1] for p in pieces] or [10.0]) + 2 * MARGIN
    body = []
    for p in pieces:
        x0, y0, x1, y1 = p["bbox"]
        # flip y: a point (px, py) is drawn at (px - x0 + x, y1 - py + MARGIN)
        body.append(f'<g id="{escape(p["name"])}" transform="translate({_n(x - x0)} {_n(y1 + MARGIN)}) scale(1 -1)">')
        for pan in p["panels"]:
            body.append(f'<path d="{_d(pan["outline"], True)}" fill="#f8fafc" stroke="none"/>')
        for pan in p["panels"]:
            run, kind = [], None
            for s in pan["outline"] + [None]:
                k = s.get("kind") if s else None
                if s is None or k != kind:
                    if run and kind is not None:
                        body.append(_path(run, kind))
                    run, kind = [], k
                if s is not None:
                    run.append(s)
        for h in p.get("hinges", []):
            body.append(_path(h["segments"], h["kind"]))
        for ln in p.get("lines", []):
            body.append(_path(ln["segments"], ln["kind"], ln.get("closed", False)))
        for nk in p.get("nicks", []):
            body.append(f'<circle cx="{_n(nk["at"][0])}" cy="{_n(nk["at"][1])}" r="0.8" fill="none" stroke="{NOTE}" '
                        'stroke-width="0.2"/>')
        for d in p.get("dimensions", []):
            a, b = d["from"], d["to"]
            off = d.get("offset", 0.0)
            dx, dy = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / ln * off, dx / ln * off
            body.append(f'<path d="M{_n(a[0] + nx)} {_n(a[1] + ny)} L{_n(b[0] + nx)} {_n(b[1] + ny)}" fill="none" '
                        f'stroke="{NOTE}" stroke-width="0.2"/>')
            label = d.get("label")
            label = label["text"] if isinstance(label, dict) else label or _n(ln)
            mx, my = (a[0] + b[0]) / 2 + nx, (a[1] + b[1]) / 2 + ny
            body.append(f'<text transform="translate({_n(mx)} {_n(my + 1)}) scale(1 -1)" font-size="3" '
                        f'text-anchor="middle" fill="{NOTE}" font-family="sans-serif">{escape(str(label))}</text>')
        for t in p.get("texts", []):
            s = t["string"]["text"] if isinstance(t["string"], dict) else t["string"]
            anchor = {"center": "middle", "start": "start", "end": "end"}[t.get("anchor", "center")]
            body.append(f'<text transform="translate({_n(t["at"][0])} {_n(t["at"][1])}) rotate({_n(t.get("rotate", 0))}) '
                        f'scale(1 -1)" font-size="{_n(t.get("height", 3) / 0.7)}" text-anchor="{anchor}" '
                        f'fill="{NOTE}" font-family="sans-serif">{escape(s)}</text>')
        body.append("</g>")
        x += (x1 - x0) + GAP
    width = max(x - GAP + MARGIN, 2 * MARGIN)
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{_n(width)}mm" height="{_n(height)}mm" '
            f'viewBox="0 0 {_n(width)} {_n(height)}">')
    return "\n".join([head, f'<rect width="{_n(width)}" height="{_n(height)}" fill="#ffffff"/>'] + body + ["</svg>"]) + "\n"
