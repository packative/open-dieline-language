"""Parsing: the normative Lark grammar, turned into a small tree with fixed child slots.

The grammar file of the repository is loaded as it is. Anonymous tokens are kept during
parsing so that optional parts (`else`, `from`, `as`, ...) can be told apart, and are
dropped when the tree is built.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from lark import Lark, Token, Tree
from lark.exceptions import UnexpectedInput

from .diagnostics import OdlError

_NAMED = {"NAME": "name", "NUMBER": "num", "STRING": "str", "CMP_OP": "op", "MUL_OP": "op"}


class Node:
    """A syntax node: `kind`, a list of children (`ch`) and a source position."""

    __slots__ = ("kind", "ch", "line", "col", "pos", "end")

    def __init__(self, kind, ch, line=None, col=None, pos=None, end=None):
        self.kind = kind
        self.ch = ch
        self.line = line
        self.col = col
        self.pos = pos
        self.end = end

    def __deepcopy__(self, memo):
        return self

    def __repr__(self):
        return f"Node({self.kind}, {self.ch!r})"

    @property
    def value(self):
        return self.ch


def grammar_path() -> Path:
    env = os.environ.get("ODL_GRAMMAR")
    if env:
        return Path(env)
    here = Path(__file__).resolve()
    for parent in here.parents:
        cand = parent / "grammar" / "odl.lark"
        if cand.exists():
            return cand
    raise FileNotFoundError("grammar/odl.lark not found; set ODL_GRAMMAR")


_parser = None


def _lark() -> Lark:
    global _parser
    if _parser is None:
        _parser = Lark(grammar_path().read_text(encoding="utf-8"), parser="lalr", lexer="basic",
                       maybe_placeholders=False, keep_all_tokens=True, propagate_positions=True)
    return _parser


def _unescape(tok: str) -> str:
    return re.sub(r"\\([\"\\])", r"\1", tok[1:-1])


def _is_kw(x, word=None):
    return isinstance(x, Token) and (word is None or str(x) == word)


def _find(raw, word):
    for i, x in enumerate(raw):
        if _is_kw(x, word):
            return i
    return -1


def _after(raw, word):
    i = _find(raw, word)
    return raw[i + 1] if i >= 0 else None


def _nodes(raw):
    return [x for x in raw if isinstance(x, Node)]


def _of(raw, *kinds):
    for x in raw:
        if isinstance(x, Node) and x.kind in kinds:
            return x
    return None


def _split_blocks(raw):
    """Split `{ a } else { b }` style children into blocks at the braces."""
    blocks, cur, depth = [], None, 0
    for x in raw:
        if _is_kw(x, "{"):
            cur = []
        elif _is_kw(x, "}"):
            blocks.append(cur)
            cur = None
        elif cur is not None and isinstance(x, Node):
            cur.append(x)
    return blocks


def _build_if(kind, raw, mk):
    cond = _nodes(raw)[0]
    i_else = _find(raw, "else")
    head = raw if i_else < 0 else raw[:i_else]
    then = mk("block", _split_blocks(head)[0])
    other = None
    if i_else >= 0:
        tail = raw[i_else + 1:]
        if tail and isinstance(tail[0], Node) and tail[0].kind == kind:
            other = tail[0]
        else:
            other = mk("block", _split_blocks(tail)[0])
    return mk(kind, [cond, then, other])


def _build(rule, raw, mk):
    n = _nodes(raw)
    if rule == "atom":                       # "(" expr ")"
        return n[0]
    if rule in ("if_stmt", "folding_if", "step_if"):
        return _build_if(rule, raw, mk)
    if rule == "for_stmt":
        i = _find(raw, "{")
        head = _nodes(raw[:i])
        return mk(rule, [head[0], head[1], head[2] if len(head) > 2 else None, mk("block", _nodes(raw[i:]))])
    if rule == "any_name":
        return mk("anyname", str(raw[0].ch if isinstance(raw[0], Node) else raw[0]))
    if rule == "lstring":
        tr = {}
        for lang in n[1:]:
            tr[lang.ch[0]] = lang.ch[1]
        return mk(rule, [n[0].ch, tr])
    if rule == "lang_tag":
        x = raw[0]
        return mk(rule, str(x.ch) if isinstance(x, Node) else str(x))
    if rule == "lang":
        return mk(rule, [n[0].ch, n[1].ch])
    if rule == "design":
        title = n[1] if len(n) > 1 and n[1].kind == "lstring" else None
        return mk(rule, [n[0].ch, title, n[2 if title else 1:]])
    if rule == "component":
        i_close = _find(raw, ")")
        head = _nodes(raw[:i_close])
        tail = raw[i_close + 1:]
        on = None
        if _is_kw(tail[0], "on"):
            on = tail[1].ch
            tail = tail[2:]
        return mk(rule, [head[0].ch, head[1:], on, _nodes(tail)])
    if rule == "cparam":
        return mk(rule, [n[0].ch, n[1], n[2] if len(n) > 2 else None])
    if rule == "export":
        return mk(rule, [x.ch for x in n])
    if rule == "material":
        return mk(rule, [n[0].ch, n[1].ch, n[2] if len(n) > 2 else None])
    if rule == "param":
        i_eq = _find(raw, "=")
        rest = _nodes(raw[i_eq + 1:])
        default, rest = rest[0], rest[1:]
        lo = hi = None
        if _find(raw, "in") >= 0:
            lo, hi, rest = rest[0], rest[1], rest[2:]
        return mk(rule, [n[0].ch, n[1], default, lo, hi, _of(rest, "lstring"), _of(rest, "attr_block")])
    if rule == "output":
        return mk(rule, [n[0].ch, n[1], _of(n[2:], "lstring"), _of(n[2:], "attr_block")])
    if rule == "table":
        return mk(rule, [n[0].ch, n[1]])
    if rule == "type":
        return mk(rule, [n[0].ch, n[1:] if len(n) > 1 else None])
    if rule == "enum_item":
        return mk(rule, [n[0].ch, n[1] if len(n) > 1 else None])
    if rule == "piece":
        i_open = _find(raw, "{")
        head = _nodes(raw[:i_open])
        of = _after(raw[:i_open], "of")
        return mk(rule, [head[0].ch, _of(head[1:], "lstring"), of.ch if of else None, _nodes(raw[i_open:])])
    if rule == "let":
        return mk(rule, [n[0].ch, n[1]])
    if rule in ("require", "check"):
        return mk(rule, [n[0], n[1] if len(n) > 1 else None])
    if rule == "panel":
        i_eq = _find(raw, "=")
        head = _nodes(raw[:i_eq])
        rest = _nodes(raw[i_eq + 1:])
        return mk(rule, [head[0], head[1].ch if len(head) > 1 else None, rest[0],
                         _of(rest[1:], "attach", "placement"), _of(rest[1:], "attr_block")])
    if rule in ("attach", "use_attach"):
        frm, to = _after(raw, "from"), _after(raw, "to")
        if rule == "attach":
            return mk(rule, [n[0], frm, to, _after(raw, "as")])
        return mk(rule, [n[0], frm, to, _of(n, "mirrored") is not None])
    if rule == "placement":
        return mk(rule, [n[0], _after(raw, "rotate"), _of(n, "mirrored") is not None])
    if rule == "hinge":
        return mk(rule, [n[0], n[1], _after(raw, "along"), _after(raw, "as"), _of(n[2:], "attr_block")])
    if rule in ("draw", "text"):
        i_eq = _find(raw, "=")
        head = raw[:i_eq]
        rest = _nodes(raw[i_eq + 1:])
        kind = _of(_nodes(head), "kind_spec") if rule == "draw" else None
        return mk(rule, [kind, _of(_nodes(head), "target"), _after(head, "in"), rest[0],
                         _of(rest[1:], "placement"), _of(rest[1:], "attr_block")])
    if rule == "dimension":
        return mk(rule, [n[0], n[1], n[2], n[3] if len(n) > 3 else None])
    if rule == "group":
        return mk(rule, [n[0], mk("block", n[1:])])
    if rule == "mirror":
        return mk(rule, [n[0], n[1], n[2]])
    if rule == "nick":
        return mk(rule, [n[0], n[1] if len(n) > 1 else None])
    if rule == "use":
        return mk(rule, [n[0], n[1], _of(n[2:], "use_attach", "placement"), _of(n[2:], "attr_block")])
    if rule == "target":
        parts, i = [], 0
        while i < len(raw):
            x = raw[i]
            if _is_kw(x, "["):
                parts.append(("idx", raw[i + 1]))
                i += 3
                continue
            if isinstance(x, Node) and x.kind == "name":
                parts.append(("name", x.ch))
            i += 1
        return mk(rule, parts)
    if rule == "kind_spec":
        return mk(rule, [n[0].ch, n[1:]])
    if rule == "folding":
        title = n[1] if len(n) > 1 and n[1].kind == "lstring" else None
        return mk(rule, [n[0].ch, title, n[2 if title else 1:]])
    if rule == "step":
        label = n[0] if n and n[0].kind == "lstring" else None
        return mk(rule, [label, n[1 if label else 0:]])
    if rule == "fold":
        return mk(rule, [n[:-1], n[-1]])
    if rule == "join":
        op = "through" if _find(raw, "through") >= 0 else "to"
        return mk(rule, [n[0].ch, n[1].ch, n[2], op, n[3], n[4] if len(n) > 4 else None])
    if rule == "fit":
        return mk(rule, [n[0], n[1].ch, n[2], n[3] if len(n) > 3 else None])
    if rule == "attr":
        return mk(rule, [n[0].ch, n[1]])
    if rule == "arg":
        if _find(raw, ":") >= 0:
            return mk(rule, [n[0].ch, n[1]])
        return mk(rule, [None, n[0]])
    if rule == "sum":
        out = []
        for x in raw:
            out.append(x if isinstance(x, Node) else str(x))
        return mk(rule, out)
    if rule in ("term", "cmp"):
        return mk(rule, [x if x.kind != "op" else x.ch for x in n])
    if rule == "member":
        return mk(rule, [n[0], n[1].ch])
    if rule == "arc_shape":
        return mk(rule, [str(raw[0]), n[0]])
    if rule in ("arc_dir", "large", "mirrored"):
        return mk(rule, str(raw[0]))
    if rule == "follow_opt":
        return mk(rule, [str(raw[0]), n[0] if n else None])
    if rule == "corner":
        return mk(rule, [str(raw[0]), n[0]])
    if rule == "seg_opts":
        name = _after(raw, "as")
        return mk(rule, [name.ch if name else None, _of(n, "kind_spec"), _of(n, "corner")])
    if rule == "arc_to":
        d = _of(n, "arc_dir")
        return mk(rule, [n[0], _of(n, "arc_shape"), d.ch if d else None, _of(n, "large") is not None,
                         _of(n, "seg_opts")])
    if rule == "follow":
        return mk(rule, [n[0], n[1:]])
    if rule == "split":
        return mk(rule, n)
    return mk(rule, n)


def _convert(t):
    if isinstance(t, Token):
        kind = _NAMED.get(t.type)
        if kind is None:
            return t
        val = _unescape(str(t)) if kind == "str" else str(t)
        return Node(kind, val, t.line, t.column, t.start_pos, t.end_pos)
    raw = [_convert(c) for c in t.children]
    meta = t.meta
    line = getattr(meta, "line", None)
    col = getattr(meta, "column", None)
    pos = getattr(meta, "start_pos", None)
    end = getattr(meta, "end_pos", None)

    def mk(kind, ch):
        return Node(kind, ch, line, col, pos, end)

    return _build(str(t.data), raw, mk)


def parse(source: str) -> Node:
    """Parse a source file. Raises OdlError E100 or E101."""
    head = re.sub(r"#[^\n]*", "", source).lstrip()
    if not re.match(r"odl\b", head):
        raise OdlError("E101", "the file does not start with a version line such as `odl 0.3`",
                       Node("start", [], 1, 1))
    try:
        tree = _lark().parse(source)
    except UnexpectedInput as exc:
        pos = Node("error", [], getattr(exc, "line", 1), getattr(exc, "column", 1))
        tok = getattr(exc, "token", None)
        what = f"unexpected `{tok}`" if tok is not None and str(tok) else "unexpected input"
        if tok is not None and getattr(tok, "type", "") == "$END":
            what = "unexpected end of file"
        raise OdlError("E100", f"the text does not match the grammar: {what}", pos) from None
    root = _convert(tree)
    return root
