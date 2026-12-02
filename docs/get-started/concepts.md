---
description: "The ideas behind ODL: designs and pieces, panels and hinges, frames, selectors, line kinds, the fold graph, and source versus resolved form."
---

# Core Concepts

## A Program Is a Recipe

An ODL program is not a drawing. It is what a drawing is computed from. A processor
evaluates the program for a set of parameter values and gets a **resolved dieline**:
exact geometry in millimetres, every line typed by its manufacturing operation.

| Form | Contains | Written by |
|---|---|---|
| Source program | Parameters, expressions, panels attached by name, components | People, generators, AI agents |
| Resolved dieline | Explicit coordinates only, as JSON or as ODL (the solved profile) | A processor, or an importer of drawings |

## Designs, Pieces, Panels

- A **design** is one package.
- A **piece** is one blank of it. Most designs have one; a tray with a lid has two.
- A **panel** is a flat region of a piece that stays rigid when the piece folds.
- A **hinge** is a fold line shared by exactly two panels.

Panels and hinges form the **fold graph**. The same graph lays out the flat blank and
folds it.

## Attaching Is the Main Operation

```odl
panel front: wall = rect(90mm, 60mm)
panel right: wall = extend(30mm) on front.right
```

`on front.right` does three things: it places `right` against that edge, makes the edge
a hinge (a crease unless you say otherwise with `as`), and adds `right` to the fold
graph behind `front`.

## Frames

Coordinates are read in a frame.

| Where you write | Frame |
|---|---|
| Directly in a piece or design | The piece frame: x right, y up, millimetres |
| In `draw ... in <panel>` or `text ... in <panel>` | The panel frame: the same axes, measured from the lower-left corner of an attached panel, or from the `at` point of a free one |
| In the body of a free component instance | The instance frame: the piece frame moved to the instance's `at` point and turned by its `rotate` angle |
| In the `path` outline of an attached panel | The hinge frame of that panel |

Inside a panel you write coordinates as you see the panel on the blank: x to the right,
y up. The one exception is the outline of an attached panel written as a `path`, which
uses the hinge frame: x along the hinge, y away from the parent. See
[chapter 5.5](../spec/05-panels-and-geometry.md).

**Pairs follow the blank too.** Where a flap option takes two values, the first is for
the left end of a horizontal hinge, or the bottom end of a vertical one:
`taper: (8deg, 20deg)` on a top or a bottom edge means left 8°, right 20°.

## Selectors

A selector names a part of a declared entity. One that matches nothing, or more than one
thing, is an error; it is never resolved by guessing.

| Selector | Meaning |
|---|---|
| `p.top`, `p.bottom`, `p.left`, `p.right` | The one straight edge of `p` facing that way on the blank |
| `p.base`, `p.outer`, `p.side_a`, `p.side_b` | Edges of an `extend` panel: the hinge, the edge opposite, the side at the left or bottom end, the side at the right or top end |
| `p.<label>` | A path segment named with `as` |
| `edge @ 50%`, `edge.mid`, `edge.length` | A point on an edge (measured from its left or bottom end), its middle, its length |
| `p.center`, `p.width`, `p.height` | Centre and extent of a panel as it lies on the blank |
| `a ~ b` | The hinge between two panels |
| `p.inside`, `p.outside` | The two faces of the board, for joins |

## Line Kinds

Every line has a kind: the operation the tooling performs.

| Kind | Operation |
|---|---|
| `cut` | Cuts through the board |
| `crease` | Presses a fold line into a channel |
| `score` | Presses or crushes a fold line, as on corrugated board |
| `perf(cut, tie)` | Perforation: cuts alternating with ties |
| `perf_crease(cut, crease)` | Cut-crease: cuts alternating with creased lengths |
| `half_cut(side, depth)` | Cuts part of the way through, from one face |
| `kiss_cut` | Cuts the top layer of a laminate |

Free outline edges are `cut`. Hinges are `crease` unless stated. Everything else is
drawn with `draw <kind>`. See [Line Kinds](../spec/06-line-kinds.md).

## Inside and Outside

The board has two faces. The **inside** faces the packed product. Fold angles are
positive when the insides of two panels turn toward each other, whichever face the
drawing shows. A box corner is `90deg`.

## Three Kinds of Checking

| Statement | Asks | When false |
|---|---|---|
| `require` | Are the inputs acceptable? | Evaluation stops |
| Built-in rules | Is the geometry well formed? | Error |
| `check` | Does the result meet the intent? | Reported; the dieline is marked invalid |

## Levels

A processor states the highest level it supports.

| Level | Name | Adds |
|---|---|---|
| 0 | Solved | Explicit geometry only |
| 1 | Parametric | Parameters, expressions, attached panels, components, checks |
| 2 | Folding-verified | Verification of joins against the folded shape |
| 3 | Solver-aided | Reserved for a later version |

## What ODL Leaves to Tools

Sheet layout, 3D rendering, artwork and physical simulation are outside the language.
ODL says what the dieline is and how it is meant to fold; each CAD system decides how to
draw, lay out and manufacture it. See [Scope](../spec/00-overview.md).
