"""Diagnostics: codes, severities and the exception that carries them (chapter 12)."""
from __future__ import annotations


class Diagnostic:
    """One error or warning with its source position."""

    __slots__ = ("code", "message", "line", "column", "file", "entities", "values")

    def __init__(self, code, message, node=None, entities=None, values=None):
        self.code = code
        self.message = message
        self.line = getattr(node, "line", None)
        self.column = getattr(node, "col", None)
        self.file = None
        self.entities = entities
        self.values = values

    @property
    def severity(self):
        return "warning" if self.code.startswith("W") or self.code == "X-UNVERIFIED" else "error"

    def to_json(self):
        out = {"code": self.code, "severity": self.severity, "message": self.message}
        if self.file:
            out["file"] = self.file
        if self.line:
            out["line"] = int(self.line)
        if self.column:
            out["column"] = int(self.column)
        if self.entities:
            out["entities"] = list(self.entities)
        if self.values:
            out["values"] = self.values
        return out

    def format(self, file=None):
        name = file or self.file or "<source>"
        return f"{name}:{self.line or 0}:{self.column or 0}: {self.code} {self.message}"


class OdlError(Exception):
    """An error that stops evaluation (steps 1 to 4 of 11.1)."""

    def __init__(self, code, message, node=None, entities=None, values=None):
        super().__init__(f"{code} {message}")
        self.diagnostic = Diagnostic(code, message, node, entities, values)

    @property
    def code(self):
        return self.diagnostic.code


def unsupported(construct, node=None):
    """The processor does not implement a construct: never a silent wrong result."""
    return OdlError("X-UNSUPPORTED", f"`{construct}` is not supported by this processor", node)
