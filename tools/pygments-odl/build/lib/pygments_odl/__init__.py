"""Pygments lexer for ODL, the Open Dieline Language (syntax highlighting only)."""
from pygments.lexer import RegexLexer, words
from pygments.token import Comment, Keyword, Name, Number, Operator, Punctuation, String, Text

__all__ = ["OdlLexer"]

KEYWORDS = (
    "along", "and", "arc", "as", "at", "bulge", "ccw", "check", "close", "component", "curve",
    "cw", "design", "draw", "drawing", "else", "export", "fit", "fold", "folding", "for",
    "hinge", "if", "import", "in", "into", "join", "kind", "large", "let", "line", "material",
    "meta", "move", "nick", "not", "odl", "of", "on", "or", "panel", "param", "path", "piece",
    "process", "radius", "require", "rotate", "split", "step", "then", "to", "use", "via",
)
TYPES = ("length", "angle", "number", "int", "bool", "string", "enum", "time")
BUILTINS = (
    "rect", "circle", "ellipse", "slot", "polygon", "extend", "min", "max", "clamp", "abs",
    "sqrt", "hypot", "floor", "ceil", "round", "mod", "sin", "cos", "tan", "asin", "acos",
    "atan", "atan2", "len", "distance", "bounds", "min_gap",
    "cut", "crease", "perf", "perf_crease", "half_cut",
)


class OdlLexer(RegexLexer):
    name = "ODL"
    aliases = ["odl"]
    filenames = ["*.odl"]
    mimetypes = ["text/x-odl"]

    tokens = {
        "root": [
            (r"\s+", Text),
            (r"#[^\n]*", Comment.Single),
            (r'"([^"\\\n]|\\.)*"', String.Double),
            (r"\d+(\.\d+)?(mm|cm|m|in|pt|deg|rad|s|%)?(?![A-Za-z_0-9])", Number),
            (words(("true", "false"), suffix=r"\b"), Keyword.Constant),
            (words(KEYWORDS, suffix=r"\b"), Keyword),
            (words(TYPES, suffix=r"\b"), Keyword.Type),
            (words(BUILTINS, suffix=r"(?=\s*\()"), Name.Builtin),
            (r"[A-Za-z_][A-Za-z_0-9]*(?=\s*:)", Name.Label),
            (r"[A-Za-z_][A-Za-z_0-9]*", Name),
            (r"\.\.|==|!=|<=|>=|[<>+\-*/=~@]", Operator),
            (r"[{}()\[\],:.]", Punctuation),
        ],
    }
