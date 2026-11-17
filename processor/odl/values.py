"""Values: quantities with a dimension, points, words, strings, and the rules of 3.2."""
from __future__ import annotations

import math
import re

from .diagnostics import OdlError

UNITS = {
    "mm": ("length", 1.0), "cm": ("length", 10.0), "m": ("length", 1000.0),
    "in": ("length", 25.4), "pt": ("length", 25.4 / 72.0),
    "deg": ("angle", 1.0), "rad": ("angle", 180.0 / math.pi),
    "s": ("time", 1.0), "%": ("number", 0.01),
}
UNIT_NAME = {"length": "mm", "angle": "deg", "time": "s", "number": "", "area": "mm2"}
ANGLE_TOL = 0.001
_NUM = re.compile(r"^(\d+(?:\.\d+)?)(mm|cm|m|in|pt|deg|rad|s|%)?$")


class Q:
    """A quantity: a value in the base unit of its dimension.

    `zero` marks the literal `0`, which has every dimension. `is_int` marks integers.
    """

    __slots__ = ("v", "dim", "zero", "is_int")

    def __init__(self, v, dim="number", zero=False, is_int=False):
        self.v = float(v)
        self.dim = dim
        self.zero = zero
        self.is_int = is_int

    def __repr__(self):
        return f"{fmt_num(self.v)}{UNIT_NAME.get(self.dim, '')}"


class Pt:
    """A point or offset: two lengths in mm, in the frame in which it was evaluated."""

    __slots__ = ("x", "y")

    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)

    def __repr__(self):
        return f"({fmt_num(self.x)}mm, {fmt_num(self.y)}mm)"

    def __iter__(self):
        yield self.x
        yield self.y


class Word:
    """A word: a value of an enumeration, a role, a kind name."""

    __slots__ = ("name",)

    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return self.name

    def __eq__(self, other):
        return isinstance(other, Word) and other.name == self.name

    def __hash__(self):
        return hash(("word", self.name))


class LString:
    """A string with optional translations (2.8)."""

    __slots__ = ("text", "translations")

    def __init__(self, text, translations=None):
        self.text = text
        self.translations = dict(translations or {})

    def __repr__(self):
        return repr(self.text)

    def __eq__(self, other):
        return isinstance(other, LString) and other.text == self.text

    def __hash__(self):
        return hash(self.text)

    def to_json(self):
        if self.translations:
            return {"text": self.text, "translations": dict(self.translations)}
        return self.text


def fmt_num(v, digits=6):
    if v != v or v in (math.inf, -math.inf):
        return str(v)
    r = round(v, digits)
    if r == int(r):
        return str(int(r))
    return repr(r)


def parse_number(text):
    m = _NUM.match(text)
    if not m:
        raise ValueError(text)
    digits, unit = m.group(1), m.group(2)
    if unit is None:
        v = float(digits)
        return Q(v, "number", zero=(v == 0.0), is_int=("." not in digits))
    dim, factor = UNITS[unit]
    return Q(float(digits) * factor, dim)


def type_name(v):
    if isinstance(v, Q):
        return "int" if (v.dim == "number" and v.is_int) else v.dim
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, Pt):
        return "point"
    if isinstance(v, LString):
        return "string"
    if isinstance(v, Word):
        return "word"
    if isinstance(v, (list, tuple)):
        return "list"
    return getattr(v, "type_name", type(v).__name__.lower())


def _mix(op, a, b, node):
    return OdlError("E203", f"`{op}` cannot combine {type_name(a)} and {type_name(b)}", node)


def add(a, b, sign, node=None):
    op = "+" if sign > 0 else "-"
    if isinstance(a, Q) and isinstance(b, Q):
        if a.dim == b.dim:
            return Q(a.v + sign * b.v, a.dim, is_int=a.is_int and b.is_int)
        if a.zero:
            return Q(sign * b.v, b.dim)
        if b.zero:
            return Q(a.v, a.dim)
        raise _mix(op, a, b, node)
    if isinstance(a, Pt) and isinstance(b, Pt):
        return Pt(a.x + sign * b.x, a.y + sign * b.y)
    raise _mix(op, a, b, node)


def mul(a, b, node=None):
    if isinstance(a, Q) and isinstance(b, Q):
        if a.dim == "number":
            return Q(a.v * b.v, b.dim, is_int=a.is_int and b.is_int and b.dim == "number")
        if b.dim == "number":
            return Q(a.v * b.v, a.dim)
        if a.dim == "length" and b.dim == "length":
            return Q(a.v * b.v, "area")
        raise _mix("*", a, b, node)
    if isinstance(a, Pt) and isinstance(b, Q) and b.dim == "number":
        return Pt(a.x * b.v, a.y * b.v)
    if isinstance(b, Pt) and isinstance(a, Q) and a.dim == "number":
        return Pt(b.x * a.v, b.y * a.v)
    raise _mix("*", a, b, node)


def div(a, b, node=None):
    if isinstance(b, Q):
        if b.v == 0.0:
            raise OdlError("E210", "division by zero", node)
        if isinstance(a, Pt) and b.dim == "number":
            return Pt(a.x / b.v, a.y / b.v)
        if isinstance(a, Q):
            if b.dim == "number":
                return Q(a.v / b.v, a.dim)
            if a.dim == b.dim:
                return Q(a.v / b.v, "number")
            if a.dim == "area" and b.dim == "length":
                return Q(a.v / b.v, "length")
    raise _mix("/", a, b, node)


def neg(a, node=None):
    if isinstance(a, Q):
        return Q(-a.v, a.dim, zero=a.zero, is_int=a.is_int)
    if isinstance(a, Pt):
        return Pt(-a.x, -a.y)
    raise OdlError("E203", f"`-` cannot be applied to {type_name(a)}", node)


def same_dim(a, b, what, node=None):
    """Bring two quantities to one dimension (the literal 0 adapts)."""
    if a.dim == b.dim:
        return a.dim
    if a.zero:
        return b.dim
    if b.zero:
        return a.dim
    raise OdlError("E203", f"{what} needs two values of the same dimension, got {type_name(a)} and {type_name(b)}", node)


def compare(op, a, b, tol, node=None):
    """Comparison with the tolerance rules of 3.5."""
    if isinstance(a, Q) and isinstance(b, Q):
        dim = same_dim(a, b, f"`{op}`", node)
        t = tol if dim == "length" else ANGLE_TOL if dim == "angle" else 0.0
        d = a.v - b.v
        if op == "==":
            return abs(d) <= t
        if op == "!=":
            return abs(d) > t
        if op == "<=":
            return d <= t
        if op == ">=":
            return d >= -t
        if op == "<":
            return d < -t
        if op == ">":
            return d > t
    if op in ("==", "!="):
        if isinstance(a, Pt) and isinstance(b, Pt):
            eq = math.hypot(a.x - b.x, a.y - b.y) <= tol
        elif isinstance(a, bool) and isinstance(b, bool):
            eq = a == b
        elif isinstance(a, (Word, LString)) and isinstance(b, (Word, LString)):
            eq = (a.name if isinstance(a, Word) else a.text) == (b.name if isinstance(b, Word) else b.text)
        elif type(a) is type(b) and not isinstance(a, (Q, Pt)):
            eq = a is b or a == b
        else:
            raise _mix(op, a, b, node)
        return eq if op == "==" else not eq
    raise _mix(op, a, b, node)


# ---- reading a value where a type is expected (3.2, plain numbers) -------------------

def as_dim(v, dim, what="value", node=None):
    """A quantity of the given dimension as a float. A plain number is read in the base unit."""
    if isinstance(v, Q):
        if v.dim == dim or v.dim == "number" or v.zero:
            return v.v
    if isinstance(v, bool) or not isinstance(v, Q):
        raise OdlError("E203", f"{what} must be a {dim}, got {type_name(v)}", node)
    raise OdlError("E203", f"{what} must be a {dim}, got {type_name(v)}", node)


def as_len(v, what="value", node=None):
    return as_dim(v, "length", what, node)


def as_angle(v, what="value", node=None):
    return as_dim(v, "angle", what, node)


def as_num(v, what="value", node=None):
    if isinstance(v, Q) and v.dim == "number":
        return v.v
    raise OdlError("E203", f"{what} must be a number, got {type_name(v)}", node)


def as_int(v, what="value", node=None):
    if isinstance(v, Q) and v.dim == "number" and abs(v.v - round(v.v)) < 1e-9:
        return int(round(v.v))
    raise OdlError("E203", f"{what} must be an integer, got {type_name(v)}", node)


def as_bool(v, what="condition", node=None):
    if isinstance(v, bool):
        return v
    raise OdlError("E203", f"{what} must be a bool, got {type_name(v)}", node)


def as_point(v, what="value", node=None):
    if isinstance(v, Pt):
        return (v.x, v.y)
    raise OdlError("E203", f"{what} must be a point, got {type_name(v)}", node)


def as_word(v, what="value", node=None, allowed=None):
    if isinstance(v, Word):
        name = v.name
    elif isinstance(v, LString):
        name = v.text
    else:
        named = getattr(v, "name", None)
        if isinstance(named, str) and not isinstance(v, (Q, Pt)):
            name = named
        else:
            raise OdlError("E203", f"{what} must be a word, got {type_name(v)}", node)
    if allowed is not None and name not in allowed:
        raise OdlError("E203", f"{what} must be one of {', '.join(allowed)}; got `{name}`", node)
    return name
