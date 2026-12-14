"""Values of the ODL evaluator: quantities with dimensions, words, strings, points."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Optional

NUM = (0, 0, 0)
LEN = (1, 0, 0)
ANG = (0, 1, 0)
TIME = (0, 0, 1)
AREA = (2, 0, 0)

UNITS = {
    "mm": (1.0, LEN), "cm": (10.0, LEN), "m": (1000.0, LEN), "in": (25.4, LEN),
    "pt": (25.4 / 72, LEN), "deg": (1.0, ANG), "rad": (180 / math.pi, ANG),
    "s": (1.0, TIME), "%": (0.01, NUM),
}


class OdlError(Exception):
    """An error of evaluation, with its code (chapter 12)."""

    def __init__(self, code: str, message: str, node: Any = None, entities: list[str] | None = None):
        super().__init__(f"{code} {message}")
        self.code = code
        self.message = message
        self.line = getattr(getattr(node, "meta", None), "line", None) if node is not None else None
        self.column = getattr(getattr(node, "meta", None), "column", None) if node is not None else None
        if node is not None and self.line is None:
            self.line = getattr(node, "line", None)
            self.column = getattr(node, "column", None)
        self.entities = entities
        # The file of the position: set on the trees of an imported file (2.1); None for the main file.
        self.file = getattr(getattr(node, "meta", None), "odl_file", None) if node is not None else None


def dim_name(d: tuple) -> str:
    return {NUM: "number", LEN: "length", ANG: "angle", TIME: "time", AREA: "area"}.get(d, f"length^{d[0]}")


@dataclass(frozen=True)
class Q:
    """A number with a dimension: (length exponent, angle exponent, time exponent).

    Lengths are millimetres, angles degrees, times seconds.
    """

    v: float
    d: tuple = NUM
    literal_zero: bool = False

    def _check(self, o: "Q", op: str) -> tuple:
        if self.d == o.d:
            return self.d
        if self.literal_zero or (self.d == NUM and self.v == 0 and o.d != NUM):
            return o.d
        if o.literal_zero or (o.d == NUM and o.v == 0 and self.d != NUM):
            return self.d
        raise OdlError("E203", f"`{op}` mixes a {dim_name(self.d)} with a {dim_name(o.d)}")

    def __add__(self, o: "Q") -> "Q":
        return Q(self.v + o.v, self._check(o, "+"))

    def __sub__(self, o: "Q") -> "Q":
        return Q(self.v - o.v, self._check(o, "-"))

    def __mul__(self, o: "Q") -> "Q":
        return Q(self.v * o.v, tuple(a + b for a, b in zip(self.d, o.d)))

    def __truediv__(self, o: "Q") -> "Q":
        if o.v == 0:
            raise OdlError("E210", "division by zero")
        return Q(self.v / o.v, tuple(a - b for a, b in zip(self.d, o.d)))

    def __neg__(self) -> "Q":
        return Q(-self.v, self.d)

    def cmp(self, o: "Q", tol: float) -> int:
        d = self._check(o, "compare")
        t = tol if d == LEN else (tol * 1e-2 if d == ANG else 1e-9)
        diff = self.v - o.v
        if abs(diff) <= t:
            return 0
        return -1 if diff < 0 else 1

    @property
    def is_int(self) -> bool:
        return self.d == NUM and abs(self.v - round(self.v)) < 1e-9

    def __repr__(self) -> str:
        unit = {NUM: "", LEN: "mm", ANG: "deg", TIME: "s"}.get(self.d, f"[{self.d}]")
        return f"{self.v:g}{unit}"


@dataclass(frozen=True)
class Word:
    """A bare word that is not a declared name: a kind, a role, an enum value."""

    name: str

    def __repr__(self) -> str:
        return self.name


@dataclass
class LStr:
    text: str
    translations: dict = field(default_factory=dict)

    def to_json(self):
        if self.translations:
            return {"text": self.text, "translations": dict(self.translations)}
        return self.text


@dataclass
class Tup:
    """A coordinate tuple `(x, y)` as written: read in the current frame where it is used."""

    items: list


@dataclass(frozen=True)
class Pt:
    """A position on the blank, in the piece frame."""

    x: float
    y: float

    @property
    def xy(self):
        return (self.x, self.y)


@dataclass
class Kind:
    name: str
    args: dict = field(default_factory=dict)

    def __eq__(self, o):
        return isinstance(o, Kind) and self.name == o.name and self.args == o.args

    def __hash__(self):
        return hash(self.name)


TOOLING = {"cut", "crease", "score", "perf", "perf_crease", "half_cut", "kiss_cut", "untooled"}
FOLDING_KINDS = {"crease", "score", "perf", "perf_crease", "half_cut"}
MARKING = {"glue_area", "grain_mark"}
ANNOTATION = {"annotation", "construction"}


def kind_class(k: Kind) -> str:
    if k.name in MARKING:
        return "marking"
    if k.name in ANNOTATION:
        return "annotation"
    if k.name.startswith("x_"):
        action = k.args.get("action")
        return "annotation" if action == "none" else "tooling"
    return "tooling"


def json_value(v: Any) -> Any:
    if isinstance(v, Q):
        return "infinity" if math.isinf(v.v) else v.v
    if isinstance(v, Word):
        return v.name
    if isinstance(v, LStr):
        return v.to_json()
    if isinstance(v, (bool, int, float, str)) or v is None:
        return v
    if isinstance(v, Pt):
        return [v.x, v.y]
    if isinstance(v, Tup):
        return [json_value(i) for i in v.items]
    if isinstance(v, (list, tuple)):
        return [json_value(i) for i in v]
    if isinstance(v, dict):
        return {k: json_value(x) for k, x in v.items()}
    if isinstance(v, Kind):
        return {"name": v.name, "args": json_value(v.args)}
    name = getattr(v, "name", None)
    return name if isinstance(name, str) else str(v)
