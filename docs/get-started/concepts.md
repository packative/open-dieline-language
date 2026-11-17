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
| In the outline of an attached panel, or in `draw ... in <panel>` | That panel's frame |

The frame of an attached panel is its **hinge frame**: x runs along the hinge, y points
away from the parent panel. This matters when you write coordinates inside an attached
panel. Which way x runs depends on the edge:

| Attached on | Local origin | Local x runs | Local y runs |
|---|---|---|---|
| `p.top` | left end of the edge | to the right | up |
| `p.right` | top end | down | to the right |
| `p.bottom` | right end | to the left | down |
| `p.left` | bottom end | up | to the left |

To stay clear of frames, use selectors instead of numbers: `back.base @ 50%`,
`front.center`. A selector names a fixed place on the blank and is converted into
whatever frame you are writing in.

## Selectors

A selector names a part of a declared entity. One that matches nothing, or more than one
thing, is an error; it is never resolved by guessing.

| Selector | Meaning |
|---|---|
| `p.top`, `p.bottom`, `p.left`, `p.right` | The one straight edge of `p` facing that way on the blank |
| `p.base`, `p.outer`, `p.side_a`, `p.side_b` | Edges of an `extend` panel: the hinge, the edge opposite, the two sides |
| `p.<label>` | A path segment named with `as` |
| `edge @ 50%`, `edge.mid`, `edge.length` | A point on an edge, its middle, its length |
| `p.center`, `p.width`, `p.height` | Centre and extent of a panel in its own frame |
| `p.inside`, `p.outside` | The two faces of the board, for joins |

## Line Kinds

Every line has a kind: the operation the tooling performs.

| Kind | Operation |
|---|---|
| `cut` | Cuts through the board |
| `crease` | Presses a fold line |
| `perf(cut, tie)` | Perforation: cuts alternating with ties |
| `perf_crease(cut, crease)` | Cut-crease: cuts alternating with creased lengths |
| `half_cut(side, depth)` | Cuts part of the way through, from one face |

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
