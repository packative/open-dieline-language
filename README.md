# ODL: Open Dieline Language

ODL is a text language for packaging dielines. A program names the panels of a package,
the fold lines between them, the cuts, creases, perforations and half cuts in the board,
the material, and how the flat blank folds into its shape. A processor computes the exact
die drawing and the folded model from it.

Status: **draft 0.3**. The language is being specified. A reference processor in
[`processor/`](processor/README.md) evaluates programs to JSON, SVG and the solved
profile; it is a draft too. See [`ROADMAP.md`](ROADMAP.md).

```odl
odl 0.3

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

## What the language covers

| Area | In ODL |
|---|---|
| Parameters | Typed, with units, ranges, defaults and labels in several languages; roles and groups; tables; outputs |
| Structure | Named panels attached edge to edge or to part of an edge; fillets; groups and mirror; loops; reusable components that supply panels or runs of outline |
| Line kinds | `cut`, `crease`, `score`, `perf`, `perf_crease`, `half_cut`, `kiss_cut`, `emboss`, each with its arguments; bridges and nicks; print and annotation kinds; custom kinds |
| Material | Class, caliper, grain or flute direction, bend radius; usable in expressions |
| Folding | Named foldings with steps, signed fold angles, curved creases; joins between faces, between edges, and of a tab through a slot; multi-piece fits with defined placement |
| Verification | `require` on inputs, built-in geometry rules, `check` on results, checkable joins |
| Output | A resolved dieline (JSON) and a solved profile that is itself ODL |

## Repository layout

| Path | Content |
|---|---|
| [`docs/`](docs/index.md) | The documentation site: guides, examples, reference, pages for AI agents |
| [`docs/spec/`](docs/spec/00-overview.md) | The language specification, chapters 0 to 13 |
| [`grammar/odl.lark`](grammar/odl.lark) | The normative grammar (LALR(1)) |
| [`schema/`](schema/odl-resolved.schema.json) | JSON Schema of the resolved dieline |
| [`examples/`](examples) | Complete programs |
| [`tests/invalid/`](tests/invalid) | Programs the grammar must reject |
| [`mkdocs.yml`](mkdocs.yml), [`tools/docs_hooks.py`](tools/docs_hooks.py) | Site build; writes `llms.txt`, `llms-full.txt` and a Markdown copy of every page |
| [`AGENTS.md`](AGENTS.md) | Entry point for AI agents working with ODL or in this repository |
| [`processor/`](processor/README.md) | The reference processor: Python package `odl`, command line, tests |
| [`tools/check.py`](tools/check.py) | Parses every example and every code block of the documentation |
| [`tools/build_figures.py`](tools/build_figures.py) | Draws the figures of the documentation with the processor |

## Build and check

```sh
pip install -r tools/requirements.txt
python tools/check.py        # grammar against examples and documentation
python -m pytest processor/tests -q
python -m odl resolve examples/00-sleeve.odl --svg sleeve.svg   # after: pip install ./processor
mkdocs serve                 # documentation at http://localhost:8000
```

The site is published with GitHub Pages by `.github/workflows/docs.yml`, started by hand
(Actions, "docs", Run workflow) once Pages is enabled with source "GitHub Actions".

## License

Apache License 2.0. Copyright 2026 PROVOTIVE CO., LTD. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
