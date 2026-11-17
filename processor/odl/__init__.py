"""Reference processor for ODL - Open Dieline Language, draft 0.3."""
from .resolve import resolve

__all__ = ["resolve", "to_svg", "to_solved", "__version__"]
__version__ = "0.3.0.dev0"


def to_svg(result):
    from .svg import to_svg as _f
    return _f(result)


def to_solved(result):
    from .solved import to_solved as _f
    return _f(result)
