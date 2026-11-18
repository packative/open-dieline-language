---
description: "The base of a rigid box: a greyboard tray with half-cut folds and the cover sheet glued round it, written as a wrap whose panels, allowance, turn-ins and mitred corners are derived from the board."
---

# Rigid Box

The base of a rigid box. The board is drawn; the sheet that covers it is not. A `wrap`
derives it from the board, so the two cannot drift apart.

<figure class="odl-figure" markdown>
![Flat layout of the rigid box: the board and its cover sheet](../assets/figures/example-08-flat.svg)
<figcaption>Flat layout at the default parameter values. The cover sheet is the second piece, beside the board. <span class="odl-legend-cut">Red</span>: cut.
<span class="odl-legend-crease">Blue, dashed</span>: fold line. Drawn by an ODL processor from the program below.</figcaption>
</figure>

## What It Shows

- `wrap ... on board`: one panel of the sheet for every panel of the board, with the same names
- The allowance: each wall of the sheet is longer by the caliper of the board, so the sheet reaches round the fold
- Turn-ins on every free edge of the board, hinged with `angle: 180deg`
- `corner: mitre`: turn-ins that meet at an outer corner are cut back at 45°; where two walls meet at the base they are cut along the bisector
- A statement in the body of the wrap: a `text` on its `base` panel
- The sheet folds with the board and lies on it without a `fit`
- Two materials with default values, and a `require` that limits the board the design accepts
- `bounds(cover)` in an `output` and a `check`: the size of the sheet

## Program

Source: `examples/08-rigid-box.odl`

```odl
--8<-- "examples/08-rigid-box.odl"
```
