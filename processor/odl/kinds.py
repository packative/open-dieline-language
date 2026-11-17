"""Line kinds (chapter 6): names, classes, arguments and their defaults."""
from __future__ import annotations

from .diagnostics import OdlError
from . import values as V

TOOLING = ("cut", "crease", "score", "perf", "perf_crease", "half_cut", "kiss_cut", "emboss")
PRINT = ("bleed", "safety", "glue_area", "varnish_free", "registration", "grain_mark")
ANNOTATION = ("annotation", "construction")
FOLDING = ("crease", "score", "perf", "perf_crease", "half_cut")
SIDES = ("inside", "outside")

_COMMON = {"rule": "length", "tool": "string", "bridges": "int", "bridge_width": "length"}
_ARGS = {
    "cut": {},
    "crease": {"side": SIDES, "width": "length"},
    "score": {"side": SIDES},
    "perf": {"cut": "length", "tie": "length", "pattern": ("straight", "zipper"), "angle": "angle",
             "direction": ("forward", "backward")},
    "perf_crease": {"cut": "length", "crease": "length", "side": SIDES},
    "half_cut": {"side": SIDES, "depth": "number"},
    "kiss_cut": {"side": SIDES},
    "emboss": {"side": SIDES, "height": "length"},
    "glue_area": {"face": SIDES},
    "varnish_free": {"face": SIDES},
}
_CUSTOM = {"action": ("cutting", "partial", "pressing", "none"), "fold": "bool", "side": SIDES}
#: argument names whose value is one of a fixed set of words (2.6, bare names, case 1)
WORD_ARGS = {"side", "pattern", "direction", "face", "action"}


class Kind:
    """A line kind with its arguments, defaults filled in."""

    type_name = "kind"

    def __init__(self, name, args, klass):
        self.name = name
        self.args = args
        self.klass = klass

    def __eq__(self, other):
        return isinstance(other, Kind) and other.name == self.name and other.args == self.args

    def __hash__(self):
        return hash(self.name)

    def __repr__(self):
        return self.name

    @property
    def can_fold(self):
        if self.name.startswith("x_"):
            return bool(self.args.get("fold"))
        return self.name in FOLDING

    @property
    def is_cut(self):
        return self.name == "cut"

    def to_json(self):
        out = {"name": self.name}
        if self.args:
            out["args"] = dict(self.args)
        out["class"] = self.klass
        return out


def is_known(name):
    return name in TOOLING or name in PRINT or name in ANNOTATION or name.startswith("x_")


def _convert(name, key, spec, value, node):
    what = f"argument `{key}` of `{name}`"
    if isinstance(spec, tuple):
        return V.as_word(value, what, node, spec)
    if spec == "length":
        return V.as_len(value, what, node)
    if spec == "angle":
        return V.as_angle(value, what, node)
    if spec == "number":
        return V.as_num(value, what, node)
    if spec == "int":
        return V.as_int(value, what, node)
    if spec == "bool":
        return V.as_bool(value, what, node)
    if spec == "string":
        if isinstance(value, V.LString):
            return value.text
        raise OdlError("E203", f"{what} must be a string", node)
    return value


def make(name, raw_args, process, node=None, to_json=None):
    """Build a Kind from evaluated arguments. Raises E230, E231, E204."""
    if not is_known(name):
        raise OdlError("E230", f"unknown line kind `{name}`", node)
    custom = name.startswith("x_")
    spec = dict(_CUSTOM) if custom else dict(_ARGS.get(name, {}))
    if custom or name in TOOLING:
        spec.update(_COMMON)
    args = {}
    for key, value in raw_args.items():
        if key in spec:
            args[key] = _convert(name, key, spec[key], value, node)
        elif custom:
            args[key] = to_json(value) if to_json else value
        else:
            raise OdlError("E230", f"`{name}` has no argument `{key}`", node)
    if custom:
        args.setdefault("action", "none")
        args.setdefault("fold", False)
        args.setdefault("side", "outside")
        if args["fold"] and args["action"] == "cutting":
            raise OdlError("E231", f"`{name}`: a kind that cuts through cannot fold", node)
        klass = "annotation" if args["action"] == "none" else "tooling"
    elif name in TOOLING:
        klass = "tooling"
    elif name in PRINT:
        klass = "print"
    else:
        klass = "annotation"
    if name in ("crease", "score", "perf_crease", "half_cut", "kiss_cut", "emboss"):
        args.setdefault("side", "outside")
    if name == "crease" and "width" not in args and process.get("crease_width") is not None:
        args["width"] = process["crease_width"]
    if name == "perf":
        for key, pkey in (("cut", "perf_cut"), ("tie", "perf_tie")):
            if key not in args:
                if process.get(pkey) is None:
                    raise OdlError("E204", f"`perf` needs `{key}`: give it here or as `{pkey}` in the process", node)
                args[key] = process[pkey]
        args.setdefault("pattern", "straight")
        if args["pattern"] == "zipper":
            args.setdefault("angle", 45.0)
            args.setdefault("direction", "forward")
    if name == "perf_crease":
        for key, pkey in (("cut", "perf_crease_cut"), ("crease", "perf_crease_crease")):
            if key not in args:
                if process.get(pkey) is None:
                    raise OdlError("E204", f"`perf_crease` needs `{key}`: give it here or as `{pkey}` in the process", node)
                args[key] = process[pkey]
    if name == "half_cut":
        args.setdefault("depth", 0.5)
        if not 0 < args["depth"] < 1:
            raise OdlError("E210", "`depth` of a half cut is more than 0 and less than 1", node)
    if klass == "tooling" and "rule" not in args and process.get("rule") is not None:
        args["rule"] = process["rule"]
    if "bridges" in args and name != "cut":
        raise OdlError("E230", f"`bridges` applies to `cut`, not to `{name}`", node)
    if "bridges" in args and "bridge_width" not in args and process.get("nick_width") is not None:
        args["bridge_width"] = process["nick_width"]
    return Kind(name, args, klass)


CUT = Kind("cut", {}, "tooling")
