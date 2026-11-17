---
description: "How an AI agent finds, reads and uses the ODL documentation: llms.txt, the single-file documentation, Markdown copies of pages, raw grammar and schema, a generation workflow, and current limits."
---

# For AI Agents

This page is for AI agents that write or read ODL, and for people who build them.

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
| `examples/*.odl` | Six complete programs | You need a pattern to follow |

Every HTML page links to its Markdown copy with
`<link rel="alternate" type="text/markdown">`, and every page states what it answers in
its `description`.

## How to Write ODL

1. Read the [Spec Card](spec-card.md). It is sized for a prompt.
2. Pick the closest [example](../examples/index.md) and follow its structure and names.
3. State intent, not coordinates: parameters, panels attached by edge, expressions over
   the material. Let the processor compute positions.
4. Parse the result with the grammar before returning it. A parse error gives the line,
   the column and the tokens that were expected.
5. Add `require` for the valid range of inputs and `check` for what must hold in the
   result, so that a processor can report a wrong design instead of drawing it.

```python
from lark import Lark
from lark.exceptions import LarkError

parser = Lark(open("grammar/odl.lark").read(), parser="lalr", lexer="basic", maybe_placeholders=False)

def parse_odl(source: str) -> str | None:
    """Return None when the program parses, else the error text to repair from."""
    try:
        parser.parse(source)
        return None
    except LarkError as error:
        return str(error)
```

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

- **The grammar.** A program that parses is syntactically valid ODL 0.2.
- **Determinism.** A program has one meaning. There is no hidden state and no I/O.
- **Termination.** No recursion, bounded loops. Every program evaluates in finite time.
- **Stable names.** Entities are addressed by declared names, never by position.

## What You Cannot Rely On Yet

- **There is no processor.** Nothing evaluates a program today. Parsing proves syntax
  only: names, units, selectors and geometry are not checked. Say so when you return ODL.
- **The grammar accepts more than the language allows.** It cannot enforce
  declare-before-use, types or dimensions. Follow the Spec Card, not only the grammar.
- **Draft 0.2 is unproven.** Its rules were reviewed and revised, but not yet exercised
  by an implementation. Read [Known Issues](../project/known-issues.md).
- **Some structures cannot be written.** Interlocking dividers and other pieces that
  stand at an angle to each other, and mirrored halves of an asymmetric blank, have no
  construct yet.

## Constrained Decoding

The grammar uses no lookahead and no terminal priorities, so it can be compiled for
token-level constrained decoding. Reserve keywords everywhere, as the basic lexer does.
A constrained model produces text that parses; it does not produce text that is
well-named or well-typed.

## A Prompt to Start From

```text
You write packaging dielines in ODL 0.2 (Open Dieline Language).
Follow the Spec Card exactly. Use only statements, kinds and functions listed there.
State parameters with units, ranges and defaults. Attach panels by edge; do not compute
coordinates that an expression or a selector can state. Name panels front, right, back,
left, glue_flap unless the design needs others. Add require and check statements.
Return one complete program starting with "odl 0.2". No processor exists yet: say that
the program was parsed, not evaluated.

<spec card>
```

## Telling Us What Fails

If a brief cannot be expressed, or a rule is ambiguous, that is a defect of the language.
Open an issue with the brief and the program you tried. See
[Contributing](../project/contributing.md).
