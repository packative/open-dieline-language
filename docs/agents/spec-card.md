---
description: "The whole ODL 0.1 language on one page, sized to fit in a prompt: file skeleton, every statement, units, shapes, selectors, line kinds, folding, and the mistakes to avoid."
---

# Spec Card

ODL 0.1 on one page. Sized to be pasted into a prompt. Normative detail is in the
[Reference](../reference/index.md).

## Skeleton

```odl
odl 0.1

design NAME "Title" {
  param L: length = 100mm in 20mm..500mm "Label"
  material board = folding_boxboard { caliper: 0.4mm  grain: x }
  let t = board.caliper
  require L > 20mm "message"

  panel front: wall = rect(L, 60mm)
  panel right: wall = extend(30mm) on front.right

  check right.base.length == front.right.length "message"

  folding erect {
    base: front
    step "Label" { fold right to 90deg }
  }
}
```

## Rules of Form

- First line `odl 0.1`. Line breaks do not matter. `#` starts a comment.
- Units attach to the number: `3mm`, `90deg`, `50%`, `1.5s`. Also `cm`, `m`, `in`, `pt`, `rad`.
- Declare a name before using it. Every name is declared once per design.
- Do not use a reserved word as a name:
  `along and arc as at bulge ccw check close component curve cw design draw drawing else
  export false fit fold folding for hinge if import in into join kind large let line
  material meta move nick not odl of on or panel param path piece process radius require
  rotate split step then to true use via`.
- Do not add a plain number to a length: `L + 5mm`, not `L + 5`.

## Statements

| Statement | Form |
|---|---|
| Parameter | `param NAME: TYPE = DEFAULT [in LO..HI] ["Label"]` |
| Types | `length angle number int bool string enum(a, b)` |
| Value | `let NAME = EXPR` |
| Material | `material NAME = CLASS { caliper: 3mm  grain: x }` |
| Classes | `folding_boxboard solid_board corrugated paper plastic other` |
| Piece | `piece NAME ["Title"] [of MATERIAL] { ... }` (optional when there is one blank) |
| Free panel | `panel NAME[: ROLE] = SHAPE [at (x, y)] [rotate ANGLE]` |
| Attached panel | `panel NAME[: ROLE] = SHAPE on EDGE [as KIND]` |
| Hinge between existing panels | `hinge NAME: A ~ B [as KIND]` |
| Split a panel | `split NAME: PANEL along PATH [as KIND] into A, B` |
| Linework | `draw KIND NAME [in PANEL] = SHAPE [at POINT] [rotate ANGLE]` |
| Nick | `nick EDGE @ 50% { width: 0.4mm }` |
| Loop | `for i in 0..3 { ... }` or `for w in [front, back] { ... }`; names in the body take an index: `flap[w]` |
| Condition | `if COND { ... } else { ... }` |
| Component | `component NAME(p: length = 5mm) on edge { ... export a, b }` then `use INST: NAME(args) on EDGE`; parts are `INST.a` |
| Checks | `require COND "msg"` (inputs), `check COND "msg"` (result) |
| Process | `process { method: flatbed_diecut  nicks: auto }` |

Roles: `wall base flap closure tuck dust glue lock gusset partition`.

## Shapes

| Shape | Notes |
|---|---|
| `rect(w, h, round: r, origin: center)` | Origin lower-left unless `origin: center` |
| `circle(d)`, `ellipse(w, h)`, `slot(w, h)`, `polygon(n, d)` | Centred on their origin |
| `extend(depth, inset: i, taper: a, round: r, chamfer: c)` | Only with `on`: a flap over the full edge. Options take one value or a pair `(a, b)` |
| `path { move P  line to P  arc to P radius R cw\|ccw  arc to P bulge B  curve to P via C1, C2  close }` | A segment may end with `as NAME` and `kind KIND` |

A path for an attached panel is written in the hinge frame, starts at `(b, 0)` and ends
at `(0, 0)`, where `b` is the hinge length, and has no `close`.

## Selectors

| Selector | Meaning |
|---|---|
| `p.top p.bottom p.left p.right` | The straight edge facing that way on the flat blank |
| `p.base p.outer p.side_a p.side_b` | Edges of an `extend` panel: hinge, opposite edge, side at local x = 0, side at local x = b |
| `p.LABEL` | A path segment named with `as` |
| `e.length e.chord e.start e.end e.mid`, `e @ 50%` | Edge properties; a point along an edge |
| `p.center p.width p.height p.area` | In the panel's own frame |
| `p.inside p.outside` | Faces, for joins |
| `material.caliper`, `bounds().width` | Material attribute; bounding box of the piece |

## Hinge Frame of an Attached Panel

Coordinates inside an attached panel (its `path`, or `draw ... in` it) use this frame.
`width` runs along the hinge, `height` away from the parent.

| Attached on | Origin | x runs | y runs | First value of a pair applies at |
|---|---|---|---|---|
| `.top` | left end | right | up | left end |
| `.right` | top end | down | right | top end |
| `.bottom` | right end | left | down | right end |
| `.left` | bottom end | up | left | bottom end |

Prefer selectors to coordinates: `move back.base @ 50%  line to back.outer @ 50%`.

## Line Kinds

| Kind | Arguments |
|---|---|
| `cut` | |
| `crease` | `side: inside\|outside`, `width` |
| `perf` | `cut: 3mm`, `tie: 2mm`, `pattern: straight\|zipper` |
| `perf_crease` | `cut: 4mm`, `crease: 4mm` |
| `half_cut` | `side: inside\|outside`, `depth: 50%` |
| annotation | `annotation construction bleed safety glue_area varnish_free registration` |

Free outline edges are `cut`. A hinge is `crease` unless `as KIND` says otherwise. A
closed `cut` shape drawn in a panel removes material: a hole, or a notch when it crosses
the outline. A `perf` or `half_cut` line drawn in a panel does not make it fold.

## Folding

```odl
folding NAME "Title" {
  base: front
  step "Label" {
    duration: 1s
    fold right, back to 90deg
  }
  join glue seam: glue_flap.outside to left.inside
  fit lid sits_on tray { open: 0 }
}
```

- A hinge made with `on` is named like the attached panel: `fold right` folds the hinge
  `right` hangs from. A list name folds all its items: `fold top to 90deg`.
- Angles: `0deg` flat; positive turns the inside faces toward each other; a box corner is
  `90deg`; range `-180deg..180deg`.
- Join types: `glue tuck lock contact`. Write the join after the step that closes it.
- Fit relations: `sits_on slides_into inside laminated_onto next_to`.

## Functions

`min max clamp abs sqrt hypot floor ceil round mod sin cos tan asin acos atan atan2 len
distance bounds min_gap`, and `if C then A else B`.

## Mistakes to Avoid

1. Naming a hinge by the parent. `fold right` folds the hinge of the panel named `right`.
2. Using `p.width` of an attached panel as its size across the blank. It is the size
   along the hinge. Compare edge lengths instead.
3. Writing sheet coordinates inside an attached panel. Use its hinge frame or selectors.
4. Reusing a name: a parameter and a panel cannot both be `window`.
5. `L + 5` where `L` is a length.
6. Expecting several tabs on one edge: an attached panel always spans the whole edge.
   Write the outline as one `path` instead.
7. Inventing statements or kinds. Only what is on this card exists in 0.1.
