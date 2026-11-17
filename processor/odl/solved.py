"""The solved profile (11.5): a resolved dieline written as Level 0 ODL."""
from __future__ import annotations

import math
import re

from .expr import WORD_KEYS
from .geometry import Seg, collinear, shared_boundary
from .kinds import WORD_ARGS

_NAME = re.compile(r"^[A-Za-z_][A-Za-z_0-9]*$")
_RESERVED = set("""about along and arc as at bulge ccw chamfer check close component curve cw design dimension draw
drawing else export false fillet fit fold folding follow for from group hinge if import in into join kind large let
line material meta mirror mirrored move nick not odl of on or output panel param path piece process radius require
reversed rotate split step table text then through to true use via""".split())


class _Writer:
    def __init__(self, result):
        self.r = result
        prec = result["design"]["drawing"].get("precision", 0.001)
        self.nd = max(0, int(round(-math.log10(prec)))) if prec < 1 else 0
        self.tol = result["design"]["drawing"].get("tolerance", 0.01)
        self.out = []

    # ---- values ----------------------------------------------------------------
    def num(self, v, nd=None):
        if isinstance(v, bool):
            return "true" if v else "false"
        s = f"{float(v):.{self.nd if nd is None else nd}f}"
        if "." in s:
            s = s.rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s

    def pt(self, p):
        return f"({self.num(p[0])}, {self.num(p[1])})"

    def string(self, s):
        if isinstance(s, dict):
            tr = ", ".join(f"{k if _NAME.match(k) else self.quote(k)}: {self.quote(v)}"
                           for k, v in (s.get("translations") or {}).items())
            return self.quote(s["text"]) + (f" [{tr}]" if tr else "")
        return self.quote(s)

    @staticmethod
    def quote(s):
        return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ") + '"'

    def value(self, v, key=None, words=WORD_KEYS):
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, (int, float)):
            return self.num(v, 9)
        if isinstance(v, str):
            if key in words and _NAME.match(v) and v not in ("true", "false", "and", "or", "not", "if", "then", "else"):
                return v
            return self.quote(v)
        if isinstance(v, list):
            return "[" + ", ".join(self.value(x, key, words) for x in v) + "]"
        if isinstance(v, dict):
            if "text" in v and set(v) <= {"text", "translations"}:
                return self.string(v)
            return self.block(v, words)
        return self.quote(v)

    def block(self, d, words=WORD_KEYS):
        return "{ " + "  ".join(f"{k}: {self.value(v, k, words)}" for k, v in d.items()) + " }"

    def kind(self, k):
        args = k.get("args") or {}
        if not args:
            return k["name"]
        return k["name"] + "(" + ", ".join(f"{a}: {self.value(v, a, WORD_ARGS)}" for a, v in args.items()) + ")"

    # ---- geometry --------------------------------------------------------------
    def bulge(self, s):
        a, b, c = s["from"], s["to"], s["center"]
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy)
        if ln > 1e-9:                    # put the rounded centre back on the bisector of the chord
            nx, ny = -dy / ln, dx / ln
            k = (c[0] - mx) * nx + (c[1] - my) * ny
            c = (mx + nx * k, my + ny * k)
        a0 = math.atan2(a[1] - c[1], a[0] - c[0])
        a1 = math.atan2(b[1] - c[1], b[0] - c[0])
        sweep = ((a1 - a0) if s["ccw"] else (a0 - a1)) % (2 * math.pi)
        if sweep < 1e-12:
            sweep = 2 * math.pi
        val = math.tan(sweep / 4)
        text = f"{val:.12f}".rstrip("0").rstrip(".")
        return text if s["ccw"] else "-" + text

    def opts(self, s, named, default_cut=True):
        out = ""
        name = s.get("name")
        if name and _NAME.match(name) and name not in _RESERVED and name not in named:
            named.add(name)
            out += f" as {name}"
        k = s.get("kind")
        if k is not None and not (default_cut and k["name"] == "cut" and not k.get("args")):
            out += f" kind {self.kind(k)}"
        return out

    def path(self, segs, closed, outline=False):
        named = set()
        parts = [f"move {self.pt(segs[0]['from'])}"]
        n = len(segs)
        for i, s in enumerate(segs):
            o = self.opts(s, named, outline)
            last = i == n - 1
            if s["type"] == "line":
                if last and closed:
                    parts.append("close" + o)
                    return "path { " + "  ".join(parts) + " }"
                parts.append(f"line to {self.pt(s['to'])}{o}")
            elif s["type"] == "arc":
                parts.append(f"arc to {self.pt(s['to'])} bulge {self.bulge(s)}{o}")
            else:
                parts.append(f"curve to {self.pt(s['to'])} via {self.pt(s['c1'])}, {self.pt(s['c2'])}{o}")
        if closed:
            parts.append("close")
        return "path { " + "  ".join(parts) + " }"

    @staticmethod
    def seg(s):
        if s["type"] == "line":
            return Seg.line(s["from"], s["to"])
        if s["type"] == "arc":
            return Seg.arc(s["from"], s["to"], s["center"], s["ccw"])
        return Seg.bezier(s["from"], s["c1"], s["c2"], s["to"])

    def merged_outline(self, outline):
        """Join the pieces that the hinges split an edge into."""
        out = []
        plain = lambda s: s.get("kind") is None or (s["kind"]["name"] == "cut" and not s["kind"].get("args"))  # noqa: E731
        for s in outline:
            if out:
                p = out[-1]
                same_name = p.get("name") == s.get("name")
                if same_name and plain(p) and plain(s) and p["type"] == s["type"]:
                    if s["type"] == "line" and collinear(self.seg(p), self.seg(s), 1e-6):
                        q = dict(p)
                        q["to"] = s["to"]
                        if p.get("kind") is None or s.get("kind") is None:
                            q.pop("kind", None)
                        out[-1] = q
                        continue
                    if s["type"] == "arc" and p["ccw"] == s["ccw"] and \
                            math.hypot(p["center"][0] - s["center"][0], p["center"][1] - s["center"][1]) < 1e-6:
                        q = dict(p)
                        q["to"] = s["to"]
                        out[-1] = q
                        continue
            out.append(dict(s))
        return out

    # ---- document --------------------------------------------------------------
    def line(self, text, indent=0):
        self.out.append("  " * indent + text)

    def write(self):
        r = self.r
        d = r["design"]
        self.line(f"odl {r.get('odl', '0.3')}")
        self.line("")
        title = " " + self.string(d["title"]) if d.get("title") else ""
        self.line(f"design {d['name']}{title} {{")
        if d.get("meta"):
            self.line("meta " + self.block(d["meta"]), 1)
        dr = {k: v for k, v in d["drawing"].items() if k != "units"}
        self.line("drawing " + self.block(dr), 1)
        for m in r.get("materials", []):
            attrs = {("name" if k == "trade_name" else k): v for k, v in m.items() if k not in ("name", "class")}
            self.line(f"material {m['name']} = {m['class']} " + self.block(attrs), 1)
        if r.get("process"):
            self.line("process " + self.block(r["process"]), 1)
        for p in r.get("pieces", []):
            self.piece(p)
        for f in r.get("foldings", []):
            if f["name"] != "default":
                self.folding(f)
        self.line("}")
        return "\n".join(self.out) + "\n"

    def piece(self, p):
        self.line("")
        title = " " + self.string(p["title"]) if p.get("title") else ""
        of = f" of {p['material']}" if p.get("material") else ""
        self.line(f"piece {p['name']}{title}{of} {{", 1)
        if p.get("count", 1) != 1:
            self.line(f"count: {p['count']}", 2)
        if p.get("grain_axis"):
            self.line(f"grain_axis: {p['grain_axis']}", 2)
        outlines = {}
        for pan in p["panels"]:
            role = f": {pan['role']}" if pan.get("role") else ""
            outline = self.merged_outline(pan["outline"])
            outlines[pan["name"]] = [self.seg(s) for s in outline]
            attrs = " " + self.block(pan["attributes"]) if pan.get("attributes") else ""
            self.line(f"panel {pan['name']}{role} = {self.path(outline, True, True)}{attrs}", 2)
        for h in p.get("hinges", []):
            a, b = h["panels"]
            segs = [self.seg(s) for s in h["segments"]]
            shared = shared_boundary(outlines[a], outlines[b], self.tol)
            whole = abs(sum(s.length() for s in shared) - sum(s.length() for s in segs)) <= self.tol
            along = "" if whole else " along " + self.path(h["segments"], False)
            attrs = dict(h.get("attributes") or {})
            if "angle" in h:
                attrs = {"angle": h["angle"], **attrs}
            tail = " " + self.block(attrs) if attrs else ""
            self.line(f"hinge {h['name']}: {a} ~ {b}{along} as {self.kind(h['kind'])}{tail}", 2)
        for ln in p.get("lines", []):
            where = f" in {ln['panel']}" if ln.get("panel") else ""
            attrs = " " + self.block(ln["attributes"]) if ln.get("attributes") else ""
            self.line(f"draw {self.kind(ln['kind'])} {ln['name']}{where} = "
                      f"{self.path(ln['segments'], ln['closed'])}{attrs}", 2)
        for t in p.get("texts", []):
            where = f" in {t['panel']}" if t.get("panel") else ""
            rot = f" rotate {self.num(t['rotate'], 6)}deg" if t.get("rotate") else ""
            attrs = {k: t[k] for k in ("height", "anchor", "face") if k in t}
            attrs.update(t.get("attributes") or {})
            self.line(f"text {t['name']}{where} = {self.string(t['string'])} at {self.pt(t['at'])}{rot} "
                      + self.block(attrs), 2)
        for dm in p.get("dimensions", []):
            attrs = {k: dm[k] for k in ("offset", "label", "along") if k in dm}
            attrs.update(dm.get("attributes") or {})
            self.line(f"dimension {dm['name']} = {self.pt(dm['from'])} to {self.pt(dm['to'])} " + self.block(attrs), 2)
        for nk in p.get("nicks", []):
            self.line(f"nick {self.pt(nk['at'])} {{ width: {self.num(nk['width'])} }}", 2)
        self.line("}", 1)

    def folding(self, f):
        self.line("")
        title = " " + self.string(f["title"]) if f.get("title") else ""
        self.line(f"folding {f['name']}{title} {{", 1)
        if f.get("bases"):
            self.line("base: [" + ", ".join(f["bases"]) + "]", 2)
        if "tolerance" in f:
            self.line(f"tolerance: {self.num(f['tolerance'], 6)}", 2)
        for k, v in (f.get("attributes") or {}).items():
            self.line(f"{k}: {self.value(v, k)}", 2)
        joins = f.get("joins", [])

        def write_joins(after):
            for j in joins:
                if j["after_step"] != after:
                    continue
                ops = []
                for o in j["operands"]:
                    if "face" in o:
                        ops.append(f"{o['panel']}.{o['face']}")
                    elif "edge" in o:
                        ops.append(f"{o['panel']}.{o['edge']}")
                    elif "line" in o:
                        ops.append(o["line"])
                    else:
                        ops.append(o["panel"])
                word = "through" if j["form"] == "slot" else "to"
                attrs = " " + self.block(j["attributes"]) if j.get("attributes") else ""
                self.line(f"join {j['type']} {j['name']}: {ops[0]} {word} {ops[1]}{attrs}", 2)
        write_joins(0)
        for i, st in enumerate(f.get("steps", []), 1):
            label = " " + self.string(st["label"]) if st.get("label") else ""
            self.line(f"step{label} {{", 2)
            if "duration" in st:
                self.line(f"duration: {self.num(st['duration'], 6)}", 3)
            for k, v in (st.get("attributes") or {}).items():
                self.line(f"{k}: {self.value(v, k)}", 3)
            for fo in st["folds"]:
                self.line(f"fold {fo['hinge']} to {self.num(fo['angle'], 6)}deg", 3)
            self.line("}", 2)
            write_joins(i)
        for ft in f.get("fits", []):
            attrs = {k: v for k, v in ft.items() if k not in ("piece", "relation", "target", "placement", "attributes",
                                                              "at")}
            if "at" in ft:
                attrs["at"] = ft["at"]
            attrs.update(ft.get("attributes") or {})
            body = "{ " + "  ".join(
                f"{k}: " + ("[" + ", ".join(v) + "]" if k == "at" else f"({self.num(v[0])}, {self.num(v[1])})"
                            if k == "offset" else self.value(v, k)) for k, v in attrs.items()) + " }"
            self.line(f"fit {ft['piece']} {ft['relation']} {ft['target']} {body}", 2)
        self.line("}", 1)


def to_solved(result):
    """Write a resolved dieline as an ODL program in the solved profile."""
    return _Writer(result).write()
