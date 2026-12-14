---
description: "A step-by-step tutorial that builds a sleeve in ODL: parameters, material, panels attached edge to edge, a window, a tear line and a folding."
---

# Your First Dieline

This page builds a complete design in six steps: an open-ended sleeve with a window and
a tear line. It takes about ten minutes to read.

!!! note "What you can run today"
    The [Python package](../reference/syntax-checker.md) of this repository
    (`pip install open-dieline-language` from the first release on, or
    `pip install ./validator` from a checkout) checks the syntax
    (`odl-lang check sleeve.odl`), computes the drawing (`odl-lang resolve sleeve.odl`)
    and writes DXF (`odl-lang dxf sleeve.odl -o sleeve.dxf`).
    [ODL Studio](../reference/studio.md) draws it next to the program.

## 1. Start a Design

Every file starts with the language version. A `design` is one package.

```odl
odl 0.5

design sleeve "Open-ended sleeve" {
}
```

## 2. Declare the Inputs

A `param` is an input with a type, a default and a range. The string is a label for
user interfaces. Lengths carry their unit with no space: `90mm`.

```odl
param L: length = 90mm in 30mm..300mm "Inner length"
param W: length = 30mm in 10mm..150mm "Inner width"
param H: length = 60mm in 20mm..300mm "Sleeve depth"
```

## 3. Name the Material

The material gives the board thickness (`caliper`) and the grain direction. `let` names
a derived value; here the thickness, for use in sizes.

```odl
material board = folding_boxboard { caliper: 0.4mm  grain: x }
let t = board.caliper
```

## 4. Build the Panels

The first panel is a free rectangle. Every other panel is attached to an edge of an
earlier one with `on`. That one statement places the panel, makes the shared edge a
crease, and records which panel folds from which.

```odl
panel front: wall = rect(90mm, 60mm)
panel right: wall = extend(30mm) on front.right
panel back: wall = extend(90mm) on right.right
panel left: wall = extend(29.6mm) on back.right
panel glue_flap: glue = extend(12mm, taper: 10deg) on front.left
```

- `front.right` is the edge of `front` that faces right on the blank. `top`, `bottom`,
  `left` and `right` always mean directions on the flat blank.
- `extend(depth)` is a flap over the full edge. `taper` leans its sides in.
- The word after the colon (`wall`, `glue`) is the panel's role. It does not change
  geometry; tools use it.
- In the real program the sizes are `L`, `W`, `H` and `W - t`: the last wall is one
  board thickness narrower so the tube closes.

## 5. Add Linework

`draw` adds lines that are not panel outlines. The kind comes first. A closed `cut`
shape removes material: here, a window.

```odl
draw cut window in front = rect(45mm, 30mm, round: 4mm, origin: center) at front.center
draw perf(cut: 3mm, tie: 1mm) tear_line in back = path {
  move (45mm, 0mm)
  line to (45mm, 60mm)
}
```

Coordinates inside `in back` are measured from the lower-left corner of `back`, x to the
right and y up, as you see the panel on the blank. The tear line runs up the middle of
the back wall. In the full program it is written with the parameters: `(L / 2, 0mm)` to
`(L / 2, H)`.

## 6. Fold It

A `folding` says how the blank becomes the package. Angles are positive toward the
inside of the package, so every wall of a box folds by `90deg`. A `join` states which
faces end up together.

```odl
folding erect {
  base: front
  step "Form the sleeve" {
    fold right, back, left, glue_flap to 90deg
  }
  join glue seam: glue_flap.outside to left.inside
  join contact corner: left.right to front.left
}
```

The first join says the glue flap lies against the inside of the last wall. The second
says the free edge of that wall meets the front: the tube closes. A processor can verify
both from the geometry.

The hinge of an attached panel is named like the panel, so `fold right` folds the
crease that `right` hangs from.

## The Whole Program

```odl
--8<-- "examples/00-sleeve.odl"
```

<figure class="odl-figure" markdown>
![Flat layout of the sleeve](../assets/figures/example-00-flat.svg)
<figcaption>The blank: <span class="odl-legend-cut">cut</span>,
<span class="odl-legend-crease">crease</span>, perforation in orange.</figcaption>
</figure>

## Next

- [Core Concepts](concepts.md): frames, selectors and the fold graph in more depth.
- [Cookbook](../guide/cookbook.md): windows, notches, tear strips, loops, components.
- [Examples](../examples/index.md): five more complete programs.
