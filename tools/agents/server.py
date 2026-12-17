"""Local stdio tools for ODL. Never open paths supplied by the client."""
import re
from pathlib import Path

import odl_lang
from mcp.server.fastmcp import FastMCP
from odl_lang.dxf import NOT_EXPORTED, piece_offsets
from odl_lang.tooling import tooling_of_piece

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = {p.stem: p for p in sorted((ROOT / "examples").glob("*.odl"))}
server = FastMCP("Open Dieline Language")
Params = dict[str, float | str | bool]
# Kinds that are not tooling. The DXF export omits the same kinds with annotations=False.
NOT_TOOLING = NOT_EXPORTED | {"annotation", "grain_mark", "glue_area"}


def line_colors() -> dict[str, str]:
    """Resolve the --line-* tokens of ODL Studio's stylesheet to colours."""
    css = (ROOT / "studio/web/src/styles.css").read_text(encoding="utf-8")
    tokens = dict(re.findall(r"--([\w-]+):\s*([^;]+);", css))

    def value(name: str) -> str:
        text = tokens[name].strip()
        ref = re.fullmatch(r"var\(--([\w-]+)\)", text)
        return value(ref.group(1)) if ref else text
    return {name[5:]: value(name) for name in tokens if name.startswith("line-")}


COLORS = line_colors()


@server.tool()
def odl_get_spec() -> str:
    """Read the versioned ODL spec card before writing a design."""
    return (ROOT / "docs/agents/spec-card.md").read_text(encoding="utf-8")


@server.tool()
def odl_list_templates() -> list[str]:
    """List the bundled template identifiers."""
    return list(TEMPLATES)


@server.tool()
def odl_get_template(name: str) -> str:
    """Return editable source for one identifier from odl_list_templates."""
    if name not in TEMPLATES:
        raise ValueError("Unknown template. Use odl_list_templates.")
    return TEMPLATES[name].read_text(encoding="utf-8")


def evaluate(source: str, params: Params | None) -> dict:
    if len(source.encode()) > 1_000_000:
        raise ValueError("The source exceeds one million bytes.")
    return odl_lang.resolve(source, params, files={})


@server.tool()
def odl_validate(source: str, params: Params | None = None) -> dict:
    """Check syntax and evaluate a single file. Return validity and diagnostics."""
    result = evaluate(source, params)
    return {key: result[key] for key in ("valid", "diagnostics")}


@server.tool()
def odl_resolve(source: str, params: Params | None = None) -> dict:
    """Resolve one ODL source string into geometry with optional parameter overrides."""
    return evaluate(source, params)


@server.tool()
def odl_update_parameters(source: str, params: Params) -> dict:
    """Recalculate a variant. Return the overrides and resolved design, preserving source."""
    return {"params": params, "resolved": evaluate(source, params)}


def valid_design(source: str, params: Params | None) -> dict:
    result = evaluate(source, params)
    if not result["valid"]:
        raise ValueError("Invalid design. Run odl_validate and fix its diagnostics.")
    return result


@server.tool()
def odl_export_dxf(source: str, params: Params | None = None) -> str:
    """Return DXF text for a valid design without writing to disk."""
    return odl_lang.to_dxf(valid_design(source, params))


@server.tool()
def odl_render(source: str, params: Params | None = None) -> str:
    """Preview tooling as SVG text. Curves are sampled. Annotations, grain marks and glue areas are omitted."""
    result = valid_design(source, params)
    paths = []
    xs, ys = [], []
    for piece, offset in zip(result["pieces"], piece_offsets(result)):
        for kind, segment in tooling_of_piece(piece):
            if kind in NOT_TOOLING:
                continue
            points = []
            for x, y in segment.flatten():
                xs.append(x + offset)
                ys.append(-y)
                points.append(f"{x + offset:.5f},{-y:.5f}")
            color = COLORS.get(kind.replace("_", "-"), COLORS["custom"])
            paths.append(f'<polyline stroke="{color}" points="{" ".join(points)}"/>')
    if not paths:
        raise ValueError("No tooling to preview.")
    box = (min(xs) - 2, min(ys) - 2, max(xs) - min(xs) + 4, max(ys) - min(ys) + 4)
    view = " ".join(map(str, box))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}" '
            'fill="none" stroke-width="0.35">' + "".join(paths) + "</svg>")


if __name__ == "__main__":
    server.run(transport="stdio")
