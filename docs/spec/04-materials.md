---
description: "Materials: the board values a dieline depends on (caliper, grain, bend radius, allowances), how expressions use them, and how a CAD system supplies them."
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

The first name is how the program refers to the material. The second is a **label** for
the kind of board, a word of the author's choice (`corrugated`, `carton`, `greyboard`).
The language attaches no meaning to it; it is carried to the resolved dieline.

A material holds the values of the board that the geometry depends on. Which board is
used is decided outside the program: the values written here are defaults, and the
system that evaluates the design may supply others (4.5).

## 4.1 Labels

There is no fixed list of labels and no check on them. Catalogues of boards, papers and
their trade names belong to the systems that use ODL.

## 4.2 Attributes

| Key | Type | Default | Meaning |
|---|---|---|---|
| `caliper` | length | required | Board thickness, at least `0mm`. `0mm` is a board whose thickness the geometry ignores (below). |
| `grain` | `x`, `y`, `none` | `none` | The direction the board is stiffer along, as an axis of the piece frame: the machine direction of paperboard, the direction of the flutes of corrugated board. |
| `bend_radius` | length | by `walls` | Inner radius of a 90° fold (9.4). Defaults: 0.5 × caliper without `flute`; with `flute`, 1 × caliper for one wall and 1.25 × caliper for more. |
| `flute` | string | none | Flute profile of corrugated board: `"E"`, `"B"`, `"C"`, `"BC"`, ... |
| `walls` | int | 1 | Number of fluted layers of corrugated board. |
| `inside_loss` | length | none | How much shorter than the crease-to-crease size the inside of a folded panel is, per 90° fold. |
| `outside_gain` | length | none | How much longer than the crease-to-crease size the outside of a folded panel is, per 90° fold. |
| `ref` | string | none | Code of this board in an external board table. |

Other keys are passed through to the resolved dieline unchanged.

**A caliper of 0.** A caliper below `0mm` is an error (E201). A caliper of `0mm` is
allowed: every allowance that is a multiple of the caliper is 0, and the drawing shows
the nominal sizes. A designer uses it for a first sketch, for a sample cut from thin card,
or for a drawing that is compensated later. The defaults derived from the caliper follow
it: `bend_radius` is 0, a wrap's `corner_gap` and `allowance` are 0 (5.12), and the
default folding `tolerance` is 0.2 mm (9.1). A `half_cut` keeps its `depth` as a fraction
of the caliper (6.1), which is 0. Nothing else in the language divides by the caliper; a
division by it in a program is E210, as every division by zero is.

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

## 4.5 Binding a material

The values of a material are inputs of an evaluation, like parameters (3.3). A processor
MUST let its caller supply any attribute of any material of a design, addressed as
`<material>.<key>`: `board.caliper`, `board.grain`. A supplied value replaces the one
the program states, before anything else is evaluated (11.1).

- A supplied value has the type of the attribute (E201). A bare number is read in
  millimetres for a length and in degrees for an angle.
- A value for a material the design does not declare is E200.
- `caliper` MUST be known after binding: stated in the program or supplied (E204). A
  supplied caliper below `0mm` is E201, as a stated one is (4.2).
- A program SHOULD state the values it was designed with, so that it evaluates alone.
- A `require` may limit the boards a design accepts:
  `require board.caliper <= 3mm "Not for double-wall board"`. A design that cannot be
  drawn without a board says so:

    ```odl
    require board.caliper > 0mm "This design needs the board thickness"
    ```

The resolved dieline records the values that were used.

