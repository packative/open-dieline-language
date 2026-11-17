---
description: "Material classes and attributes (caliper, grain, bend radius) and how expressions use them for board allowances."
---

# 4. Materials

```
material = "material" NAME "=" NAME [ "{" { attribute } "}" ]
```

```odl
material board = corrugated {
  flute: "B"
  caliper: 3mm
  grain: y
  bend_radius: 3mm
}
```

The first name is how the program refers to the material. The second is its class.

## 4.1 Classes

| Class | Meaning |
|---|---|
| `folding_boxboard` | Coated carton board for folding cartons. |
| `solid_board` | Solid fibre board, greyboard, chipboard. |
| `corrugated` | Corrugated board; give `flute` and `walls`. |
| `paper` | Paper for wraps, liners and labels. |
| `plastic` | Plastic sheet (PET, PP). |
| `other` | Anything else. |

A processor MUST accept an unknown class with a warning (W401) and treat it as `other`.

## 4.2 Attributes

| Key | Type | Default | Meaning |
|---|---|---|---|
| `caliper` | length | required | Board thickness. |
| `grain` | `x`, `y`, `none` | `none` | The direction the board is stiffer along, as an axis of the piece frame: the machine direction of paperboard, the direction of the flutes of corrugated board. |
| `bend_radius` | length | by class | Inner radius of a 90° fold (9.4). Defaults: carton and paper 0.5 × caliper, single-wall corrugated 1 × caliper, double-wall 1.25 × caliper. |
| `flute` | string | none | Flute profile of corrugated board: `"E"`, `"B"`, `"C"`, `"BC"`, ... |
| `walls` | int | 1 | Number of fluted layers of corrugated board. |
| `inside_loss` | length | none | How much shorter than the crease-to-crease size the inside of a folded panel is, per 90° fold. |
| `outside_gain` | length | none | How much longer than the crease-to-crease size the outside of a folded panel is, per 90° fold. |
| `ref` | string | none | Code of this board in an external board table. |
| `grammage` | number | none | Mass per area in g/m². |
| `stiffness_md`, `stiffness_cd` | number | none | Bending stiffness along and across the grain, in mN·m. |
| `outside`, `inside` | string | none | Surface of each face: `"kraft"`, `"white"`, `"coated"`, ... |
| `name` | string | none | Trade name or grade. |

Other keys are passed through to the resolved dieline unchanged.

## 4.3 Using a material

A material's numeric attributes are available to expressions: `board.caliper`,
`board.bend_radius`. This is how a design compensates for board thickness:

```odl
let t = board.caliper
panel left: wall = extend(W - t) on back.right
```

Changing the material then changes the allowances with no other edit. `inside_loss` and
`outside_gain`, where a board table gives them, do the same job more precisely than a
multiple of the caliper: `rect(L + 2 * board.inside_loss, H)`. A piece takes its
material with `of` (2.5).

## 4.4 Grain

`grain` states the direction on the flat blank. A design may draw a grain mark itself
with the kind `grain_mark` (6.3); otherwise a tool that wants one places it. A piece may
state its own `grain_axis` (2.5). Checks may use it:

```odl
check board.grain == y "Flutes must run vertically in the walls"
```
