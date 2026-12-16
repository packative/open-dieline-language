---
description: "The whole ODL 0.6 language on one page, sized to fit in a prompt: file skeleton, every statement, units, shapes, selectors, line kinds, folding and joins, and the mistakes to avoid."
---

# Spec Card

ODL 0.6 on one page. Sized to be pasted into a prompt. Normative detail is in the
[Reference](../reference/index.md).

## Skeleton

```odl
odl 0.6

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

- First line `odl 0.6`. Line breaks do not matter. `#` starts a comment.
- Units attach to the number: `3mm`, `90deg`, `50%`, `1.5s`. Also `cm`, `m`, `in`, `pt`, `rad`.
- Declare a name before using it. Every entity name is declared once per design.
- Do not declare a reserved word as a name:
  `about along and arc as at bulge ccw chamfer check close component curve cw design
  dimension draw drawing drawn else export false fillet fit fold folding follow for free
  from group hinge if import in into join kind large let line material merge meta mirror
  mirrored move nick not odl of on or output panel param path piece process radius relate
  require reversed rotate split step table text then through to true use via wrap`.
- Roles, line kinds, join types and enum values are words, not names: a panel may be
  named `tuck` and have the role `tuck`.
- Do not add a plain number to a length: `L + 5mm`, not `L + 5`. The literal `0` is fine.

## Statements

| Statement | Form |
|---|---|
| Parameter | `param NAME: TYPE = DEFAULT [in LO..HI]` (`*` leaves a side open: `in 5mm..*`) `[drawn at EXPR] ["Label"] [{ role: length, group: "Size", show_when: COND }]` |
| Drawn value | `param H2: length = 40mm in 0mm..* drawn at min(H2, H1)`: the design is drawn with `min(H2, H1)`, reads it everywhere, and reports W201 when it differs from the value given. The expression reads every parameter at its given value, and materials; no `let` |
| Output | `output NAME = EXPR "Label"` (a value shown read-only) |
| Table | `table NAME { key_a: { x: 1mm }  key_b: { x: 2mm } }`, read as `NAME[enum_value].x` |
| Types | `length angle time number int bool string enum(a "Label A", b)` |
| Value | `let NAME = EXPR` |
| Material | `material NAME = LABEL { caliper: 3mm  grain: x }`. LABEL is any word. The values are defaults: the system that evaluates the design may supply `NAME.caliper` and the others. `caliper: 0mm` draws the nominal sizes (every allowance in calipers is 0); below `0mm` is an error. No print areas (bleed, safety, varnish, foil) exist in the language |
| Piece | `piece NAME ["Title"] [of MATERIAL] { count: 1  grain_axis: y  ... }` (optional when there is one blank) |
| Free panel | `panel NAME[: ROLE] = SHAPE [at (x, y)] [rotate ANGLE] [mirrored]` |
| Attached panel | `panel NAME[: ROLE] = SHAPE on EDGE [from A to B] [as KIND]` |
| Hinge between existing panels | `hinge NAME: A ~ B [along PATH] [as KIND]`. A curved hinge is one arc, one curve, or a chain of tangent segments bending to one side |
| Split a panel | `split NAME: PANEL along PATH [as KIND] into A, B` |
| Merge panels | `merge NAME[: ROLE] from A, B [, C]`: one panel from panels that share boundary; the shared boundary carries no line, and `A`, `B` stop being panels |
| Linework | `draw KIND NAME [in PANEL] = SHAPE [at POINT] [rotate ANGLE]` |
| Text | `text NAME [in PANEL] = "string" at POINT { height: 3mm, anchor: center, valign: middle }`. Vertical alignment is `bottom`, `middle` or `top` of the capital height. |
| Dimension | `dimension NAME = POINT to POINT { offset: -10mm, unit: "mm", decimals: 2 }`. Use 0–9 places. A supplied `label` replaces the number. |
| Group, mirror | `group G { ... }` then `mirror H: G about axis(POINT, 90deg)`; entities are `G.name`, `H.name` |
| Nick | `nick EDGE @ 50% { width: 0.4mm }` |
| Loop | `for i in 0..3 { ... }` or `for w in [front, back] { ... }`; names in the body take an index: `flap[w]` |
| Wrap | `wrap NAME on PIECE { face: outside  turn_in: 15mm  corner: mitre }`: the sheet glued onto a board piece, derived from it, with turn-ins on its free edges. Panels are `NAME.<panel>`, turn-ins `<edge>.turn_in` |
| Condition | `if COND { ... } else { ... }`. Directly in a design a block may hold `piece` blocks instead of geometry, so an option adds or removes a blank |
| Component | `component NAME(p: length = 5mm) on edge { ... export a, b }` then `use INST: NAME(args) on EDGE`. Without `on`: `use INST: NAME(args) [at POINT] [rotate ANGLE]`; its body reads `top`, `left`, `width` and coordinates in its own turned frame. Add `mirrored` to reflect the instance. Parts are `INST.a`. A design of an imported file is used the same way: `use t: lib.tray(L: 300mm)`, every entity exported |
| Checks | `require COND "msg"` (inputs), `check COND "msg"` (result) |
| Free value, relation (Level 3 processors only) | `free X: length = START in A..B`, then `relate mate(TAB, SLOT) in FOLDING`, `relate align(P, Q, axis: x)`, `relate symmetric(A, B, about: LINE)`, `relate clearance(A, B) >= 1mm in FOLDING`, or any comparison. The processor picks X so the relations hold |
| Process | `process { method: flatbed_diecut  nicks: auto }` |

Roles: `wall base flap closure tuck dust glue lock gusset partition`.

## Shapes

| Shape | Notes |
|---|---|
| `rect(w, h, round: r, origin: center)` | Origin lower-left unless `origin: center` |
| `circle(d)`, `ellipse(w, h)`, `slot(w, h)`, `polygon(n, d)` | Centred on their origin |
| `extend(depth, inset: i, taper: a, round: r, chamfer: c)` | Only with `on`: a flap over the edge, or over the part given by `from ... to` |
| `path { move P  line to P  arc to P radius R cw\|ccw  arc to P bulge B  curve to P via C1, C2  follow PATH  close }` | Exactly one `move`, first. Between `move` and `close`, `if COND { segments } else { segments }` and `for i in A..B { segments }` add or drop segments. A segment may end with `as NAME`, `kind KIND`, then `fillet R` or `chamfer C` for the corner at its end (`0mm` = sharp) |

A pair of values in `extend` is `(left, right)` on a horizontal hinge and
`(bottom, top)` on a vertical one. `from A to B` is measured the same way.

## Coordinates

| Where | Frame |
|---|---|
| In a piece | x right, y up, mm |
| In `draw ... in P`, `text ... in P` | Same axes. Origin: the lower-left corner of an attached panel; the `at` point of a free panel (for `rect` that is also its lower-left corner) |
| In the body of a free component instance | Instance frame: the piece frame moved to `at` and turned by `rotate` |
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
| `perf` | `cut`, `tie` (or `perf_cut`, `perf_tie` in `process`), `pattern: straight\|zipper` |
| `perf_crease` | `cut`, `crease` (or the process values) |
| `half_cut` | `side: inside\|outside`, `depth: 50%` |
| `kiss_cut` | `side` |
| any tooling kind | `rule: 0.71mm`, `tool: "id"` |
| marking | `glue_area grain_mark` |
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
- Fit relations: `sits_on slides_into inside laminated_onto next_to crosses`.
- `defaults: { crease: 90deg, perf: 0deg }` then `fold all to defaults` folds every hinge
  not named elsewhere by its kind.
- `if COND { ... }` works inside a folding and inside a step.

## Functions

`min max clamp abs sqrt hypot floor ceil round mod sin cos tan asin acos atan atan2 len
distance bounds min_gap panel_at hinge_at axis`, and `if C then A else B`.

## Strings

Any title, label or message may carry translations: `"Inner length" [ko: "내측 길이", ja: "内寸長さ"]`.
Inside a `group`, names are bare; outside, `GROUP.name`. An `output` may be named only by a `check` or another `output`.

## Mistakes to Avoid

1. Naming a hinge by the parent. `fold right` folds the hinge of the panel named `right`.
2. Writing hinge-frame coordinates in `draw ... in P`. There x is right and y is up,
   from the corner of `P`. Only a `path` outline of an attached panel uses
   the hinge frame.
3. Reusing an entity name: a parameter and a drawn line cannot both be `window`.
4. `L + 5` where `L` is a length.
5. Leaving out `cut` and `tie` on `perf` when the process gives no `perf_cut` and
   `perf_tie`: the language has no default.
6. For a tube, stating the glue join only. Add the edge join that says it closes.
7. Inventing statements or kinds. Only what is on this card exists in 0.6; for a special
   rule use an `x_` kind.
