"""ODL, the Open Dieline Language: syntax checker, reference processor and DXF export.

    import odl_lang
    problems = odl_lang.check(source)        # [] when the text is valid ODL syntax
    tree = odl_lang.parse(source)            # a Lark tree, or SyntaxProblem raised
    dieline = odl_lang.resolve(source)       # the resolved dieline (11.3), as a dict
    text = odl_lang.to_dxf(dieline)          # the resolved dieline as DXF
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

from lark import Lark, Token, Tree
from lark.exceptions import LarkError, UnexpectedCharacters, UnexpectedEOF, UnexpectedToken

__all__ = ["VERSION", "Problem", "SyntaxProblem", "check", "grammar_path", "grammar_text", "parse", "reserved_words",
           "resolve", "directory_files", "to_dxf", "odl_to_dxf"]
__version__ = "0.6.0.dev0"

#: The language version this grammar defines.
VERSION = "0.6"


@dataclass
class Problem:
    """One finding of the syntax check."""

    code: str            # E100 syntax, E101 version line
    message: str
    line: int | None = None
    column: int | None = None
    expected: list[str] | None = None

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v is not None}

    def format(self, filename: str = "<text>") -> str:
        where = f"{filename}:{self.line}:{self.column}" if self.line else filename
        return f"{where}: {self.code} {self.message}"


class SyntaxProblem(Exception):
    """Raised by :func:`parse` when the text is not valid ODL syntax."""

    def __init__(self, problem: Problem):
        super().__init__(problem.format())
        self.problem = problem


def grammar_path() -> Path:
    """Path of the normative grammar file (Lark syntax)."""
    return Path(__file__).resolve().parent / "odl.lark"


def grammar_text() -> str:
    return grammar_path().read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def _parser() -> Lark:
    # The basic lexer reserves keywords everywhere, as the specification requires.
    return Lark(grammar_text(), parser="lalr", lexer="basic", maybe_placeholders=False, propagate_positions=True)


@lru_cache(maxsize=1)
def reserved_words() -> tuple[str, ...]:
    """The reserved words of the language, read from the grammar."""
    words = {t.pattern.value for t in _parser().terminals
             if t.pattern.type == "str" and t.pattern.value.isalpha() and t.pattern.value.islower()}
    return tuple(sorted(words))


def _names(expected) -> list[str]:
    names = {t.name: t for t in _parser().terminals}
    out = []
    for item in sorted(expected or []):
        term = names.get(item)
        out.append(term.pattern.value if term is not None and term.pattern.type == "str" else item.lower())
    return out


def parse(source: str) -> Tree:
    """Parse a text. Returns the syntax tree, or raises :class:`SyntaxProblem`."""
    try:
        tree = _parser().parse(source)
    except UnexpectedToken as err:
        got = "the end of the text" if err.token.type == "$END" else f"`{err.token}`"
        raise SyntaxProblem(Problem("E100", f"unexpected {got}", err.line if err.line > 0 else None,
                                    err.column if err.column > 0 else None, _names(err.expected))) from None
    except UnexpectedCharacters as err:
        raise SyntaxProblem(Problem("E100", f"unexpected character `{source[err.pos_in_stream]}`",
                                    err.line, err.column, _names(err.allowed))) from None
    except UnexpectedEOF as err:
        raise SyntaxProblem(Problem("E100", "unexpected end of the text", expected=_names(err.expected))) from None
    except LarkError as err:  # pragma: no cover - any other parser failure
        raise SyntaxProblem(Problem("E100", str(err).splitlines()[0])) from None
    return tree


def _version_problem(tree: Tree) -> Problem | None:
    decl = next(tree.find_data("version_decl"), None)
    token = next((c for c in decl.children if isinstance(c, Token)), None) if decl is not None else None
    text = str(token) if token is not None else ""
    major, dot, minor = text.partition(".")
    if not (dot and major.isdigit() and minor.isdigit()):
        return Problem("E101", f"the version line must read `odl <major>.<minor>`, found `odl {text}`",
                       getattr(token, "line", None), getattr(token, "column", None))
    want_major, want_minor = VERSION.split(".")
    if major != want_major or int(minor) > int(want_minor):
        return Problem("E101", f"this checker reads ODL {VERSION}; the text declares {text}",
                       token.line, token.column)
    return None


def check(source: str) -> list[Problem]:
    """Check the syntax of a text. An empty list means it is valid ODL syntax.

    Reported: E100 (the text does not match the grammar, which includes a reserved word
    used as a declared name) and E101 (the version line). Nothing else is checked.
    """
    try:
        tree = parse(source)
    except SyntaxProblem as err:
        return [err.problem]
    problem = _version_problem(tree)
    return [problem] if problem else []


def resolve(source: str, params: dict | None = None, materials: dict | None = None,
            design: str | None = None, *, files=None, path: str = "main.odl") -> dict:
    """Evaluate a design into its resolved dieline (chapter 11), in the JSON form of 11.3.

    ``params`` overrides parameter defaults: numbers are millimetres for lengths and
    degrees for angles, or strings with a unit (``"120mm"``). ``materials`` overrides
    material values: ``{"board": {"caliper": 0.5}}``. Errors are reported in
    ``result["diagnostics"]`` and make ``result["valid"]`` false; they are not raised.

    Imports (2.1) are read through ``files``: a mapping of paths to texts, or a function
    from a path to its text (``None`` when it cannot be read). Paths are relative to the
    working directory, use ``/``, and never leave it; ``path`` is the main file's path in
    it. :func:`directory_files` reads them from a directory. A diagnostic in an imported
    file names it in ``file``.
    """
    from .evaluate import resolve as _resolve
    return _resolve(source, params, materials, design, files, path)


def directory_files(root: str | Path):
    """A ``files`` function for :func:`resolve` that reads imports from the directory ``root``."""
    base = Path(root).resolve()

    def read(path: str) -> str | None:
        target = (base / path).resolve()
        if base != target and base not in target.parents:
            return None
        try:
            return target.read_text(encoding="utf-8")
        except OSError:
            return None
    return read


def to_dxf(resolved: dict, **options) -> str:
    """Write a resolved dieline as DXF text (one layer per line kind)."""
    from .dxf import to_dxf as _to_dxf
    return _to_dxf(resolved, **options)


def odl_to_dxf(source: str, params: dict | None = None, *, force: bool = False, files=None,
               path: str = "main.odl", **options) -> str:
    """Resolve an ODL program and write it as DXF.

    An invalid dieline is refused with ``ValueError`` (11.4) unless ``force`` is true.
    """
    result = resolve(source, params, files=files, path=path)
    if not result["valid"] and not force:
        errors = [d for d in result["diagnostics"] if d["severity"] == "error"]
        msg = "; ".join(f"{d['code']} {d['message']}" for d in errors) or "a check failed"
        raise ValueError(f"the dieline is not valid: {msg}")
    return to_dxf(result, **options)
