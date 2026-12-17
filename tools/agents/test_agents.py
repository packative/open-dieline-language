import asyncio
import sys
from xml.etree import ElementTree

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from tools.agents.install import install
from tools.agents.server import (
    COLORS, ROOT, odl_export_dxf, odl_get_template, odl_list_templates, odl_render,
    odl_update_parameters, odl_validate,
)


def test_bundle(tmp_path):
    target = install(tmp_path)
    assert (target / "SKILL.md").is_file()
    assert (target / "references/spec-card.md").is_file()
    with pytest.raises(FileExistsError):
        install(tmp_path)
    for name in odl_list_templates():
        source = odl_get_template(name)
        assert (target / "references/examples" / (name + ".odl")).read_text(encoding="utf-8") == source
        assert odl_validate(source)["valid"]
        assert "ENTITIES" in odl_export_dxf(source)
        assert len(ElementTree.fromstring(odl_render(source))) > 0


def test_variants_and_errors():
    source = odl_get_template("00-sleeve")
    variant = odl_update_parameters(source, {"L": "123mm"})
    assert variant["resolved"]["design"]["parameters"]["L"]["value"] == 123
    assert not odl_validate(source, {"L": -1})["valid"]
    assert not odl_validate("broken")["valid"]
    with pytest.raises(ValueError):
        odl_get_template("../../LICENSE")
    for operation in (odl_export_dxf, odl_render):
        with pytest.raises(ValueError):
            operation(source, {"L": -1})


async def round_trip():
    config = StdioServerParameters(command=sys.executable, args=[str(ROOT / "tools/agents/server.py")])
    async with stdio_client(config) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            await client.initialize()
            tools = await client.list_tools()
            assert len(tools.tools) == 8
            source = odl_get_template("00-sleeve")
            for tool in tools.tools:
                args = {"source": source, "params": {"L": 125}, "name": "00-sleeve"}
                result = await client.call_tool(tool.name, {
                    key: args[key] for key in tool.inputSchema["properties"]
                })
                assert not result.isError and result.content, tool.name
            refused = await client.call_tool("odl_export_dxf", {"source": "broken"})
            assert refused.isError


def test_stdio():
    asyncio.run(round_trip())


def test_render_uses_tooling_tokens():
    tokens = {COLORS[kind] for kind in ("glue", "grain", "annotation")}
    for name in odl_list_templates():
        svg = ElementTree.fromstring(odl_render(odl_get_template(name)))
        strokes = {line.get("stroke") for line in svg}
        assert strokes <= set(COLORS.values())
        assert not strokes & tokens
