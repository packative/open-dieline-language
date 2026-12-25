<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/odl-logo-dark.svg">
  <img src="docs/assets/brand/odl-logo-light.svg" width="260" alt="ODL">
</picture>

# Open Dieline Language

**Parametric packaging dielines for people and AI agents.** Define panels, folds and cuts.
Check geometry, preview folding cartons and corrugated boxes, and export DXF.

[![Release](https://img.shields.io/badge/release-0.6-8300ff)](CHANGELOG.md)
[![License](https://img.shields.io/badge/license-Apache--2.0-8300ff)](LICENSE)
[![Grammar](https://img.shields.io/badge/grammar-LALR(1)-14101f)](grammar/odl.lark)
[![Schema](https://img.shields.io/badge/output-JSON%20Schema-14101f)](schema/odl-resolved.schema.json)
[![Agents](https://img.shields.io/badge/AI%20agents-llms.txt-14101f)](docs/agents/index.md)

[First dieline](docs/get-started/first-dieline.md) ·
[Concepts](docs/get-started/concepts.md) ·
[Cookbook](docs/guide/cookbook.md) ·
[Specification](docs/spec/00-overview.md) ·
[Examples](examples) ·
[For AI agents](docs/agents/index.md)

<br>

<img src="docs/assets/readme/hero.png" alt="An ODL program for a sleeve, and the dieline it resolves to">

</div>

## Why ODL

A die drawing is a set of lines. It does not say which lines form a panel, which panel
folds onto which, or what happens to the tuck flap when the box gets 5 mm wider. ODL
says those things, in a text file that a person, a program or an AI model can read,
write, compare and review.

| | Drawing files of loose lines | ODL |
|---|---|---|
| Unit of meaning | A line with a layer or a colour | A named panel, hinge, cut or join |
| Change a dimension | Redraw | Change one parameter |
| Folding | Not in the file | Steps, signed angles, joins that can be verified |
| Material | A note | Caliper, grain and allowances, usable in expressions |
| Mistakes | Found on the sample table | `require`, `check` and geometry rules, with error codes |
| Review | Overlay two drawings | A text diff |

[ODL-Bench](benchmarks/README.md) compares ten designs at ten sizes each. Complete ODL source used
61% fewer tokens than the reference DXF export with `o200k_base`. Compact SVG was smaller than
both for flat geometry. The benchmark includes a separate model test for parameter edits.

## A dieline in 30 lines

```odl
odl 0.6

design sleeve "Open-ended sleeve" {
  param L: length = 90mm in 30mm..300mm "Inner length"
  param W: length = 30mm in 10mm..150mm "Inner width"
  param H: length = 60mm in 20mm..300mm "Sleeve depth"

  material board = folding_boxboard { caliper: 0.4mm  grain: x }
  let t = board.caliper

  panel front: wall = rect(L, H)
  panel right: wall = extend(W) on front.right
  panel back: wall = extend(L) on right.right
  panel left: wall = extend(W - t) on back.right
  panel glue_flap: glue = extend(12mm, taper: 10deg) on front.left

  draw cut window in front = rect(L * 0.5, H * 0.5, round: 4mm, origin: center) at front.center
  draw perf(cut: 3mm, tie: 1mm) tear_line in back = path {
    move (L / 2, 0mm)
    line to (L / 2, H)
  }

  folding erect {
    base: front
    step "Form the sleeve" {
      fold right, back, left, glue_flap to 90deg
    }
    join glue seam: glue_flap.outside to left.inside
    join contact corner: left.right to front.left
  }
}
```

Read it top to bottom: three parameters with ranges, a board, five panels attached edge
to edge, a window, a tear line, and how the blank folds and where it is glued.

## Examples

<div align="center">
<img src="docs/assets/readme/gallery.png" alt="Six dielines written in ODL: a regular slotted container, a tuck end carton, a tray with lid, a pillow pack, a counter display tray and a folder">
</div>

Every drawing above comes from a complete program in [`examples/`](examples). There are eleven.

| Program | Shows |
|---|---|
| [`00-sleeve.odl`](examples/00-sleeve.odl) | The smallest complete design |
| [`01-regular-slotted-container.odl`](examples/01-regular-slotted-container.odl) | Loops, flaps on four walls, caliper in expressions |
| [`02-tuck-end-carton.odl`](examples/02-tuck-end-carton.odl) | Components, dust flaps, tuck locks |
| [`03-tray-and-lid.odl`](examples/03-tray-and-lid.odl) | Two pieces and the fit between them |
| [`04-solved-profile.odl`](examples/04-solved-profile.odl) | The canonical form with explicit coordinates |
| [`05-pillow-pack.odl`](examples/05-pillow-pack.odl) | Curved creases |
| [`06-counter-tray.odl`](examples/06-counter-tray.odl) | A side written once and mirrored, lock tabs, a table, labels in three languages |
| [`07-carton-with-options.odl`](examples/07-carton-with-options.odl) | Options that change an outline; an optional second blank |
| [`08-rigid-box.odl`](examples/08-rigid-box.odl) | A board and the sheet that wraps it, with turn-ins and mitred corners |
| [`09-curved-front-tray.odl`](examples/09-curved-front-tray.odl) | A fold on a chain of tangent arcs |
| [`10-case-from-two-halves.odl`](examples/10-case-from-two-halves.odl) | One component placed twice in its own frame, halves merged into one panel |

## What the language covers

| Area | In ODL |
|---|---|
| **Parameters** | Typed, with units, ranges, defaults and labels in several languages; roles and groups; tables; outputs |
| **Structure** | Named panels attached edge to edge or to part of an edge; fillets; groups and mirror; loops; reusable components |
| **Line kinds** | `cut`, `crease`, `score`, `perf`, `perf_crease`, `half_cut`, `kiss_cut`, each with its arguments; bridges and nicks; glue areas and annotation kinds; custom kinds |
| **Material** | The board values the geometry depends on: caliper, grain, bend radius, allowances. Usable in expressions, supplied by the CAD system |
| **Folding** | Named foldings with steps and signed angles; curved creases; joins between faces, between edges, and of a tab through a slot; fits between pieces |
| **Verification** | `require` on inputs, built-in geometry rules, `check` on results, checkable joins; every problem has a code |
| **Output** | A resolved dieline as JSON with a published schema, and a solved profile that is itself ODL |

Out of scope by decision: sheet layout, 3D rendering, print and finishing areas, and
board catalogues. A CAD system that reads ODL
does those itself.

## Quick start

[Package](https://pypi.org/project/open-dieline-language/) · [Release notes](https://github.com/packative/open-dieline-language/releases/latest)

Use `python -m pip install ./validator` instead when working on the language.

Install the latest stable processor. From a repository checkout, check all eleven examples:

```sh
python -m pip install open-dieline-language
odl-lang check examples/*.odl
```

```python
import odl_lang

for problem in odl_lang.check(open("box.odl").read()):
    print(problem)
```

The same package holds the reference processor. It evaluates a design into the
resolved dieline of chapter 11 and writes it as DXF:

```sh
odl-lang resolve examples/02-tuck-end-carton.odl -p L=100mm -o carton.json
odl-lang dxf examples/02-tuck-end-carton.odl -p L=100mm -o carton.dxf
```

`make setup` creates a virtual environment `.venv` and installs into it; `make help` lists
the common tasks: `make test`, `make check`, `make docs`,
`make studio`, `make dxf FILE=...`.

## ODL Studio

[Open the browser playground](https://opendieline.com/playground/) to edit a design and export DXF locally.

An editor for ODL: the program on the left, the resolved dieline on the right, with a
toggle for every line kind, the parameters as inputs, diagnostics linked to their line
and a DXF download.

<img src="docs/assets/readme/studio.png" alt="ODL Studio with the tuck end carton: the program on the left, the flat blank with cuts and creases on the right, and its parameters below">

```sh
make setup-studio
make studio                         # http://localhost:8010
```

See [`studio/README.md`](studio/README.md) for how to use it.

## For AI agents

[Install the ODL skill or connect the local MCP server](docs/agents/index.md).
Get a template, check a design, preview tooling and export DXF without an API key.

- The grammar is LALR(1) with no lookahead tricks, so it can drive constrained decoding.
- [`docs/agents/spec-card.md`](docs/agents/spec-card.md) holds the whole language on one page.
- The site publishes `llms.txt`, `llms-full.txt` and a Markdown copy of every page.
- [`AGENTS.md`](AGENTS.md) is the entry point for an agent working with ODL.

## Documentation

| | |
|---|---|
| [Your first dieline](docs/get-started/first-dieline.md) | A carton from an empty file, step by step |
| [Core concepts](docs/get-started/concepts.md) | Panels, hinges, frames, kinds, foldings |
| [Cookbook](docs/guide/cookbook.md) | Short answers to common construction tasks |
| [Folding guide](docs/guide/folding.md) | Steps, angles, joins and fits |
| [Specification](docs/spec/00-overview.md) | Chapters 0 to 13, normative |
| [Grammar](grammar/odl.lark) · [Schema](schema/odl-resolved.schema.json) | The two machine-readable definitions |
| [Known issues](docs/project/known-issues.md) | The limits of this version |
| [Next steps](NEXT_STEPS.md) | Open decisions and the work before the next version |
| [Proposals](proposals) | Changes under discussion |

## Repository layout

| Path | Content |
|---|---|
| [`docs/spec/`](docs/spec/00-overview.md) | The language specification |
| [`grammar/odl.lark`](grammar/odl.lark) | The normative grammar |
| [`schema/`](schema/odl-resolved.schema.json) | JSON Schema of the resolved dieline |
| [`examples/`](examples), [`tests/invalid/`](tests/invalid) | Complete programs, and programs the grammar must reject |
| [`validator/`](validator/README.md) | Python package `open-dieline-language` (import name `odl_lang`) and command line `odl-lang`: the syntax checker and the reference processor (evaluation, DXF) |
| [`studio/`](studio/README.md) | ODL Studio: an editor with a preview of the resolved dieline |
| [`skills/`](skills), [`tools/agents/`](tools/agents) | The ODL skill for AI agents and the local MCP server |
| [`benchmarks/`](benchmarks/README.md) | ODL-Bench: size comparisons and model edit trials |
| [`tools/`](tools) | The repository check, the documentation hooks and theme, the syntax highlighter |
| [`docs/`](docs/index.md), [`mkdocs.yml`](mkdocs.yml) | The documentation site |
| [`proposals/`](proposals) | Proposed changes to the language |

## Build and check

```sh
make setup                          # creates .venv and installs the tools into it
make all                            # every check below, plus the studio build
```

Or by hand, in a virtual environment:

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r tools/requirements.txt
python tools/check.py               # grammar against examples and documentation
pip install -e "validator[test]" -r studio/requirements.txt -r tools/agents/requirements.txt
python -m pytest validator/tests studio/tests tools/agents -q
(cd studio/web && pnpm install && pnpm test && pnpm build)
mkdocs serve                        # documentation at http://localhost:8000
```

## Contributing

ODL changes through proposals. Until 1.0, a minor version may change any part of
the language. Read [`CONTRIBUTING.md`](CONTRIBUTING.md),
then open an issue or add a file to [`proposals/`](proposals). Pull requests go to
`development` and carry a Conventional Commit title; releases are computed from those
titles.

## License

Apache License 2.0. See [`LICENSE`](LICENSE).
