---
description: "How an AI agent uses ODL: the installable skill, the local MCP server and its tools, llms.txt, the single-file documentation, Markdown copies of pages, raw grammar and schema, a generation workflow, and current limits."
---

# For AI Agents

This page is for AI agents that write or read ODL, and for people who build them.

## Install the ODL skill

<a href="../odl-skill.zip" download>Download the ODL skill</a> and extract its
`odl/` folder into your agent's skills directory. It includes the spec card,
the eleven editable examples and the license. Install the processor with
`python -m pip install open-dieline-language` in the environment your agent uses.

From a checkout, build the same folder directly. Replace the last argument
with the directory your agent reads. Installation leaves existing folders intact.

```sh
python tools/agents/install.py /path/to/skills
```

Try this request with the skill enabled.

> Make a sleeve with a 120 mm front, 30 mm sides and a 60 mm depth.
> Keep the window centred at half the front width. Check it at 120 and
> 140 mm. Return the source and the DXF for 120 mm.

## Connect a local MCP server

From the repository root use Python 3.12 to create an isolated environment.

```sh
python -m venv .venv
.venv/bin/python -m pip install ./validator -r tools/agents/requirements.txt
```

Register this stdio command in your client. Replace both absolute paths with
the checkout location. On Windows use the interpreter in `.venv/Scripts/`.

```json
{
  "mcpServers": {
    "odl": {
      "command": "/path/to/checkout/.venv/bin/python",
      "args": ["/path/to/checkout/tools/agents/server.py"]
    }
  }
}
```

Every tool takes plain arguments and returns text or a JSON object. `source` is the
complete text of one `.odl` file. `params` is an optional object of parameter overrides,
such as `{"L": "120mm"}`; a value is a number, a string or a boolean.

| Tool | Arguments | Result |
|---|---|---|
| `odl_get_spec` | none | The spec card as Markdown |
| `odl_list_templates` | none | The names of the bundled examples, such as `00-sleeve` |
| `odl_get_template` | `name` | The source of one listed example. An unknown name is an error |
| `odl_validate` | `source`, `params` | `{"valid": ..., "diagnostics": [...]}` |
| `odl_resolve` | `source`, `params` | The resolved dieline of chapter 11, with `valid` and `diagnostics` |
| `odl_update_parameters` | `source`, `params` (required) | `{"params": ..., "resolved": ...}`: the overrides and the resolved dieline |
| `odl_render` | `source`, `params` | An SVG preview of the tooling lines |
| `odl_export_dxf` | `source`, `params` | DXF R12 text, the same as `odl-lang dxf` |

An invalid design is not an error for `odl_validate`, `odl_resolve` and
`odl_update_parameters`: they return `valid: false` with the diagnostics of chapter 12.
`odl_render` and `odl_export_dxf` refuse an invalid design with an error; run
`odl_validate` and fix its diagnostics first.

`odl_render` draws each tooling line once, in the colours of ODL Studio. Curves are
sampled. It omits construction lines, annotations, grain marks and glue areas, like
`odl-lang dxf` with annotations off. It is a preview, not a drawing for manufacture.

Each call stands alone; the server keeps no state. Pass the overrides again for each
call, for example for the export of a variant you resolved before.
The server reads bundled examples by name and accepts single-file designs up to
one million bytes. It cannot read imports from your disk or save the result.
Use the command line for multi-file work. Run it locally on trusted inputs.
Large designs can consume significant CPU and memory.

To try a design without installing anything, open the browser playground from the
site menu. It runs the same processor in the browser.

## Where the Documentation Is

Everything on this site is also published as plain text. All paths are relative to the
site root.

| Path | Content | Use it when |
|---|---|---|
| `llms.txt` | Index of every page with a one-line description | You need to find the right page |
| `llms-full.txt` | The whole documentation as one Markdown file | You have room for all of it |
| `agents/spec-card/index.md` | The [Spec Card](spec-card.md): the language on one page | You are about to write ODL |
| `<page>/index.md` | Any page as Markdown, code included, links absolute | You need one topic in full |
| `grammar/odl.lark` | The normative grammar | You parse or constrain output |
| `schema/odl-resolved.schema.json` | JSON Schema of the resolved dieline | You read or write evaluation results |
| `examples/*.odl` | Eleven complete programs | You need a pattern to follow |

Every HTML page links to its Markdown copy with
`<link rel="alternate" type="text/markdown">`, and every page states what it answers in
its `description`.

## How to Write ODL

1. Read the [Spec Card](spec-card.md). It is sized for a prompt.
2. Pick the closest [example](../examples/index.md) and follow its structure and names.
3. State intent, not coordinates: parameters, panels attached by edge, expressions over
   the material. Let the processor compute positions.
4. Check the syntax before returning the program. A finding gives the line, the column
   and the tokens that were expected. Repair and check again.
5. Evaluate the program too (`odl-lang resolve file.odl -p L=...`), and try the ends of the
   parameter ranges: a design that is valid at its defaults often fails at an extreme.
6. Add `require` for the valid range of inputs and `check` for what must hold in the
   result, so that a processor can report a wrong design instead of drawing it.

```python
import odl_lang

def syntax_problems(source: str) -> list[str]:
    """An empty list means the text is valid ODL syntax."""
    return [p.format() for p in odl_lang.check(source)]
```

See [Syntax Checker](../reference/syntax-checker.md).

## Naming Conventions

Names carry meaning across tools and across designs. Use these unless the design calls
for others.

| Entity | Names |
|---|---|
| Body walls of a tube, in order around it | `front`, `right`, `back`, `left` |
| The flap that closes the tube | `glue_flap`, role `glue` |
| Flaps on several walls | `top[front]`, `bottom[left]`, from a loop |
| Tray or lid | `tray_base`, `tray_front`, ...; `lid_top`, `lid_front`, ... |
| Closure parts | `lid`, `tuck`, `dust` |
| Parameters | `L`, `W`, `H` for inner length, width, height |
| Board thickness | `let t = board.caliper` |
| Foldings | `erect` for the assembled pack, `shipped` for glued flat |

## What You Can Rely On

- **The grammar.** A program that parses is syntactically valid ODL 0.6.
- **Determinism.** A program has one meaning. There is no hidden state and no I/O.
- **Termination.** No recursion, bounded loops. Every program evaluates in finite time.
- **Stable names.** Entities are addressed by declared names, never by position.

## What You Cannot Rely On Yet

- **Syntax is not meaning.** The checker in this repository proves that a text matches
  the grammar. It cannot tell whether names are declared, units agree, selectors resolve
  or panels overlap. Only a processor can. Say which of the two you ran when you return
  ODL.
- **0.6 is the current release.** Read [Known Issues](../project/known-issues.md) for its limits.

## Constrained Decoding

The grammar uses no lookahead and no terminal priorities, so it can be compiled for
token-level constrained decoding. Reserve keywords everywhere, as the basic lexer does.
A constrained model produces text that parses; it does not produce text that is
well-named or well-typed.

## A Prompt to Start From

```text
You write packaging dielines in ODL 0.6 (Open Dieline Language).
Follow the Spec Card exactly. Use only statements, kinds and functions listed there.
State parameters with units, ranges and defaults. Attach panels by edge; do not compute
coordinates that an expression or a selector can state. Name panels front, right, back,
left, glue_flap unless the design needs others. Add require and check statements.
Return one complete program starting with "odl 0.6". Say whether its syntax was checked
and whether a processor evaluated it, and with which parameter values.

<spec card>
```

## Telling Us What Fails

If a brief cannot be expressed, or a rule is ambiguous, that is a defect of the language.
Open an issue with the brief and the program you tried. See
[Contributing](../project/contributing.md).
