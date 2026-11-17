# PDL: Packaging Dieline Language

PDL is a text language for packaging dielines. A program names the panels of a package,
the fold lines between them, the cuts, creases, perforations and half cuts in the board,
the material, and how the flat blank folds into its shape. A processor computes the exact
die drawing and the folded model from it.

Status: **draft 0.1**. The language is being specified; there is no reference
implementation yet. See [`ROADMAP.md`](ROADMAP.md).

```pdl
pdl 0.1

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
    move (back.width / 2, 0mm)
    line to (back.width / 2, H)
  }

  folding erect {
    base: front
    step "Form the sleeve" {
      fold right, back, left, glue_flap to 90deg
    }
    join glue seam: glue_flap.outside to left.inside
  }
}
```

## What the language covers

| Area | In PDL |
|---|---|
| Parameters | Typed, with units, ranges and defaults; derived values as expressions |
| Structure | Named panels attached edge to edge, straight or curved hinges; loops over panels; reusable components with exported parts |
| Line kinds | `cut`, `crease`, `perf`, `perf_crease`, `half_cut`, each with its arguments; nicks; annotation kinds |
| Material | Class, caliper, grain or flute direction, bend radius; usable in expressions |
| Folding (3D) | Named foldings with steps, signed fold angles, curved creases, glue / tuck / lock joins, multi-piece fits with defined placement |
| Verification | `require` on inputs, built-in geometry rules, `check` on results, checkable joins |
| Output | A resolved dieline (JSON) and a solved profile that is itself PDL |

## Repository layout

| Path | Content |
|---|---|
| [`spec/`](spec/00-overview.md) | The language specification, chapters 0 to 12 |
| [`grammar/pdl.lark`](grammar/pdl.lark) | The normative grammar (LALR(1)) |
| [`schema/`](schema/pdl-resolved.schema.json) | JSON Schema of the resolved dieline |
| [`examples/`](examples) | Complete programs |
| [`tests/invalid/`](tests/invalid) | Programs the grammar must reject |
| [`docs/design-rationale.md`](docs/design-rationale.md) | Why the language looks the way it does |
| [`tools/check.py`](tools/check.py) | Parses every example and every code block of the specification |

## Check the grammar against the examples

```sh
pip install -r tools/requirements.txt
python tools/check.py
```

## License

Apache License 2.0. Copyright 2026 PROVOTIVE CO., LTD. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
