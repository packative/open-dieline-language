---
description: "The tooling line kinds (cut, crease, perf, perf_crease, half_cut) with their arguments, annotation kinds and nicks."
---

# 6. Line kinds

Every line of a dieline has a kind: the operation the tooling performs along it. A kind
is written as a name, optionally with arguments: `crease`, `perf(cut: 3mm, tie: 1mm)`.

## 6.1 Tooling kinds

| Kind | Operation | Goes through the board | Can be a hinge |
|---|---|---|---|
| `cut` | The knife cuts through the board. | yes | no |
| `crease` | The board is pressed along the line so that it folds there. | no | yes |
| `perf` | Perforation: cuts through the board alternating with uncut ties. | in part | yes |
| `perf_crease` | Cut-crease: cuts through the board alternating with creased lengths. | in part | yes |
| `half_cut` | The knife cuts part of the way through the board, from one face. | no | yes |

Arguments:

| Kind | Argument | Type | Default | Meaning |
|---|---|---|---|---|
| `crease` | `side` | `inside`, `outside` | `outside` | The face the crease bead is raised on. The default suits a fold toward the inside. |
| `crease` | `width` | length | by process | Width of the creasing rule. |
| `perf` | `cut`, `tie` | length | `3mm`, `2mm` | Length of each cut and of each tie between cuts. |
| `perf` | `pattern` | `straight`, `zipper` | `straight` | `zipper` is the angled tear pattern of tear strips. |
| `perf_crease` | `cut`, `crease` | length | `4mm`, `4mm` | Length of each cut and of each creased length. |
| `half_cut` | `side` | `inside`, `outside` | `outside` | The face the knife enters. |
| `half_cut` | `depth` | number | `50%` | Cut depth as a fraction of the caliper, more than 0 and less than 1. |

**Layout of a dashed kind.** A dashed kind (`perf`, `perf_crease`) starts and ends with
a tie or a creased length, so it never cuts into the line it meets. A processor that
expands the pattern into individual cuts MUST lay it out as follows, so that every
processor produces the same cuts:

1. The pattern is laid out separately on each **run**: the part of the line between two
   consecutive points where it ends or meets another tooling line.
2. With run length `r`, cut length `c` and gap length `g` (the tie or the creased
   length), the number of cuts is `n = floor((r - g) / (c + g))`, and at least 0.
3. The `n` cuts are spaced `g` apart and the group is centred on the run. The two end
   gaps are equal and at least `g` long.
4. A run with `n = 0` has no cut: it is a tie, or a plain crease for `perf_crease`.
5. Lengths are measured along the line, also on a curve.

## 6.2 Where kinds appear

| Position | Allowed kinds | Default |
|---|---|---|
| A free segment of a panel outline | any tooling kind | `cut` |
| A hinge (`on ... as`, `hinge ... as`, `split ... as`) | every kind that can be a hinge | `crease` |
| `draw` (7.1) | any tooling or annotation kind | none; the kind is required |

A free outline segment with a kind other than `cut` leaves the panel attached to the
waste or to a neighbouring blank along it. This is rarely intended; a processor SHOULD
warn (W320).

A line of a hinge-capable kind drawn with `draw` inside a panel is not a hinge. The panel
stays rigid. Typical uses are a tear line (`perf`) and a relief score (`half_cut`). To
make a panel fold along a line, use `split` (5.6).

## 6.3 Annotation kinds

Annotation kinds carry information and are never tooled.

| Kind | Meaning |
|---|---|
| `annotation` | Any note or outline for people. |
| `construction` | Helper geometry; not exported to manufacturing files. |
| `bleed` | Outline of the print bleed area. |
| `safety` | Outline of the area that text and marks must stay inside. |
| `glue_area` | Area where adhesive is applied. Argument `face`: `inside` or `outside`. |
| `varnish_free` | Area kept free of coating, usually under a glue area. Argument `face`. |
| `registration` | A registration mark for print-to-cut alignment. |

## 6.4 Nicks

A nick is a short gap in a cut line that keeps the blank attached to the sheet until it
is stripped.

```odl
nick front.bottom @ 50% { width: 0.4mm }
```

The operand is a point on a `cut` line (E330 otherwise). `width` defaults to the process
value (chapter 10). A process may instead place nicks automatically (`nicks: auto`).

## 6.5 Custom kinds

A processor MUST reject a tooling kind it does not know (E230). A name that starts with
`x_` is a custom annotation kind and MUST be passed through to the resolved dieline
without interpretation.
