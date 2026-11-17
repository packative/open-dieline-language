---
description: "The whole ODL 0.2 language on one page, sized to fit in a prompt: file skeleton, every statement, units, shapes, selectors, line kinds, folding and joins, and the mistakes to avoid."
---

# Spec Card

ODL 0.2 on one page. Sized to be pasted into a prompt. Normative detail is in the
[Reference](../reference/index.md).

## Skeleton

```odl
odl 0.2

design NAME "Title" {
  param L: length = 100mm in 20mm..500mm "Label"
  material board = folding_boxboard { caliper: 0.4mm  grain: x }
  let t = board.caliper
  require L > 20mm "message"

  panel front: wall = rect(L, 60mm)
  panel right: wall = extend(30mm) on front.right

  check right.height == front.height "message"

  folding erect {
    base: front
    step "Label" { fold right to 90deg }
  }
}
```

## Rules of Form

- First line `odl 0.2`. Line breaks do not matter. `#` starts a comment.
- Units attach to the number: `3mm`, `90deg`, `50%`, `1.5s`. Also `cm`, `m`, `in`, `pt`, `rad`.
- Declare a name before using it. Every entity name is declared once per design.
- Do not declare a reserved word as a name:
  `along and arc as at bulge ccw check close component curve cw design draw drawing else
  export false fit fold folding for from hinge if import in into join kind large let line
  material meta move nick not odl of on or panel param path piece process radius require
  rotate split step text then through to true use via`.
- Roles, line kinds, join types and enum values are words, not names: a panel may be
  named `tuck` and have the role `tuck`.
- Do not add a plain number to a length: `L + 5mm`, not `L + 5`. The literal `0` is fine.

## Statements

| Statement | Form |
|---|---|
| Parameter | `param NAME: TYPE = DEFAULT [in LO..HI] ["Label"]` |
| Types | `length angle time number int bool string enum(a, b)` |
| Value | `let NAME = EXPR` |
| Material | `material NAME = CLASS { caliper: 3mm  grain: x }` |
| Classes | `folding_boxboard solid_board corrugated paper plastic other` |
| Piece | `piece NAME ["Title"] [of MATERIAL] { ... }` (optional when there is one blank) |
| Free panel | `panel NAME[: ROLE] = SHAPE [at (x, y)] [rotate ANGLE]` |
| Attached panel | `panel NAME[: ROLE] = SHAPE on EDGE [from A to B] [as KIND]` |
| Hinge between existing panels | `hinge NAME: A ~ B [as KIND]` |
| Split a panel | `split NAME: PANEL along PATH [as KIND] into A, B` |
| Linework | `draw KIND NAME [in PANEL] = SHAPE [at POINT] [rotate ANGLE]` |
| Text | `text NAME [in PANEL] = "string" at POINT { height: 3mm }` |
| Nick | `nick EDGE @ 50% { width: 0.4mm }` |
| Loop | `for i in 0..3 { ... }` or `for w in [front, back] { ... }`; names in the body take an index: `flap[w]` |
| Condition | `if COND { ... } else { ... }` |
| Component | `component NAME(p: length = 5mm) on edge { ... export a, b }` then `use INST: NAME(args) on EDGE`. Without `on`: `use INST: NAME(args) [at POINT]`. Parts are `INST.a` |
| Checks | `require COND "msg"` (inputs), `check COND "msg"` (result) |
| Process | `process { method: flatbed_diecut  nicks: auto }` |

Roles: `wall base flap closure tuck dust glue lock gusset partition`.

## Shapes

| Shape | Notes |
|---|---|
| `rect(w, h, round: r, origin: center)` | Origin lower-left unless `origin: center` |
| `circle(d)`, `ellipse(w, h)`, `slot(w, h)`, `polygon(n, d)` | Centred on their origin |
| `extend(depth, inset: i, taper: a, round: r, chamfer: c)` | Only with `on`: a flap over the edge, or over the part given by `from ... to` |
| `path { move P  line to P  arc to P radius R cw\|ccw  arc to P bulge B  curve to P via C1, C2  close }` | Exactly one `move`, first. A segment may end with `as NAME` and `kind KIND` |

A pair of values in `extend` is `(left, right)` on a horizontal hinge and
`(bottom, top)` on a vertical one. `from A to B` is measured the same way.

## Coordinates

| Where | Frame |
|---|---|
| In a piece | x right, y up, mm |
| In `draw ... in P`, `text ... in P` | Same axes. Origin: the lower-left corner of an attached panel; the `at` point of a free panel (for `rect` that is also its lower-left corner) |
| In the `path` outline of an attached panel | Hinge frame: x along the hinge, y away from the parent; start at `(b, 0)`, end at `(0, 0)`, no `close`. Top edge: origin left, x right. Right edge: origin top, x down. Bottom edge: origin right, x left. Left edge: origin bottom, x up |

Prefer selectors to numbers: `at front.center`, `at lid.outer @ 50%`.

## Selectors

| Selector | Meaning |
|---|---|
| `p.top p.bottom p.left p.right` | The straight edge facing that way on the flat blank |
| `p.base p.outer p.side_a p.side_b` | Edges of an `extend` panel: hinge, opposite edge, side at the left/bottom end, side at the right/top end |
| `p.LABEL` | A path segment named with `as` |
| `e.length e.chord e.start e.end e.mid`, `e @ 50%` | Edge properties; `@` measures from the left or bottom end; write `e @ (L / 2)` with parentheses |
| `p.width p.height p.center p.area` | As the panel lies on the blank |
| `p.depth` | Extent of an attached panel away from its hinge |
| `p.inside p.outside` | Faces, for joins |
| `a ~ b` | The hinge between two panels |
| `material.caliper`, `bounds().width` | Material attribute; bounding box of the piece |

## Line Kinds

| Kind | Arguments |
|---|---|
| `cut` | `bridges: n`, `bridge_width` |
| `crease`, `score` | `side: inside\|outside`; `crease` also `width` |
| `perf` | `cut`, `tie` (both required), `pattern: straight\|zipper` |
| `perf_crease` | `cut`, `crease` (both required) |
| `half_cut` | `side: inside\|outside`, `depth: 50%` |
| `kiss_cut` | `side` |
| `emboss` | closed shapes only; `side`, `height` |
| any tooling kind | `rule: 0.71mm`, `tool: "id"` |
| print | `bleed safety glue_area varnish_free registration` |
| annotation | `annotation construction` |
| custom | `x_NAME(action: cutting\|partial\|pressing\|none, fold: false)` |

Free outline edges are `cut`. A hinge is `crease` unless `as KIND` says otherwise. A
closed `cut` shape drawn in a panel removes material: a hole, or a notch when it crosses
the outline. A `perf` or `half_cut` line drawn in a panel does not make it fold. A hinge
folds away from the face its tool enters; the default `side: outside` folds toward the
inside.

## Folding

```odl
folding NAME "Title" {
  base: front
  step "Label" {
    duration: 1s
    fold right, back to 90deg
  }
  join glue seam: glue_flap.outside to left.inside
  join contact corner: left.right to front.left
  join lock catch: tab through slot_line
  fit lid sits_on tray { open: 0 }
}
```

- A hinge made with `on` is named like the attached panel: `fold right` folds the hinge
  `right` hangs from. `fold front ~ right` names it by its two panels. A list name folds
  all its items: `fold top to 90deg`.
- Angles: `0deg` flat; positive turns the inside faces toward each other; a box corner is
  `90deg`; range `-180deg..180deg`.
- Joins: face `to` face (they lie together), edge `to` edge (a tube or corner closes),
  panel `through` slot (a tab passes a cut). Types: `glue tuck lock contact`. Write the
  join after the step that closes it.
- Fit relations: `sits_on slides_into inside laminated_onto next_to`.
- `if COND { ... }` works inside a folding and inside a step.

## Functions

`min max clamp abs sqrt hypot floor ceil round mod sin cos tan asin acos atan atan2 len
distance bounds min_gap`, and `if C then A else B`.

## Mistakes to Avoid

1. Naming a hinge by the parent. `fold right` folds the hinge of the panel named `right`.
2. Writing hinge-frame coordinates in `draw ... in P`. There x is right and y is up,
   from the corner of `P`. Only a `path` outline of an attached panel uses
   the hinge frame.
3. Reusing an entity name: a parameter and a drawn line cannot both be `window`.
4. `L + 5` where `L` is a length.
5. Leaving out `cut` and `tie` on `perf`: they have no default.
6. For a tube, stating the glue join only. Add the edge join that says it closes.
7. Inventing statements or kinds. Only what is on this card exists in 0.2; for a special
   rule use an `x_` kind.
