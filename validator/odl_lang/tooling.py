"""Every physical line of a resolved piece, once (11.2).

An exporter writes the free outline segments, the hinges and the drawn lines, and
nothing twice: where two outlines run along each other, or a hinge lies on an outline,
the line is written once. This module works on the JSON form, so that any resolved
dieline can be exported, also one written by another processor.
"""
from __future__ import annotations

from . import geometry as g
from .geometry import Seg


def seg_from_json(d: dict) -> Seg:
    t = d["type"]
    p0, p1 = tuple(d["from"]), tuple(d["to"])
    if t == "line":
        return Seg("line", p0, p1)
    if t == "arc":
        return Seg("arc", p0, p1, center=tuple(d["center"]), ccw=bool(d["ccw"]))
    return Seg("bezier", p0, p1, c1=tuple(d["c1"]), c2=tuple(d["c2"]))


def tooling_of_piece(piece: dict, tol: float | None = None) -> list[tuple[str, Seg]]:
    """(kind name, segment) for every line of a piece, hinges first, each once."""
    tol = g.TOL if tol is None else tol
    out: list[tuple[str, Seg]] = []
    hinge_segs: list[Seg] = []
    for h in piece.get("hinges", []):
        for sd in h["segments"]:
            s = seg_from_json(sd)
            hinge_segs.append(s)
            out.append((h["kind"]["name"], s))
    emitted: list[Seg] = []

    def taken(s: Seg) -> bool:
        return any(g.seg_covered_by(s, h, tol) for h in hinge_segs) or any(g.same_seg(s, e, tol) for e in emitted)

    for p in piece.get("panels", []):
        for sd in p["outline"]:
            s = seg_from_json(sd)
            if taken(s):
                continue
            kind = sd.get("kind", {}).get("name", "cut")
            emitted.append(s)
            out.append((kind, s))
        for hole in p.get("holes", []):
            for sd in hole:
                s = seg_from_json(sd)
                if taken(s):
                    continue
                emitted.append(s)
                out.append(("cut", s))
    for ln in piece.get("lines", []):
        for sd in ln["segments"]:
            s = seg_from_json(sd)
            if any(g.same_seg(s, e, tol) for e in emitted):
                continue
            emitted.append(s)
            out.append((ln["kind"]["name"], s))
    return out
