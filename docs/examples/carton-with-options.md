---
description: "A tuck-top carton whose options change its outlines: a thumb notch and two tuck styles as blocks inside a path, a toothed edge from a loop, and a backing card that is a second blank only when asked for."
---

# Carton with Options

A tuck-top carton with a glued side seam. Its options do not switch whole panels on and off:
they change the outline of a panel, and one of them adds a second blank.

<figure class="odl-figure" markdown>
![Flat layout of the carton with options](../assets/figures/example-07-flat.svg)
<figcaption>Flat layout at the default parameter values. The backing card is the second piece. <span class="odl-legend-cut">Red</span>: cut.
<span class="odl-legend-crease">Blue, dashed</span>: fold line. Drawn by an ODL processor from the program below.</figcaption>
</figure>

## What It Shows

- `if` in a `path`: the thumb notch is two segments that the front wall has or does not have
- `if` / `else` in a `path`: one tuck panel with a rounded or a toothed edge
- `for` in a `path`: the teeth, each tip named with an index, `as tooth_tip[i]`
- A `fillet` in a block rounds the corner with whichever segment follows
- A `piece` in an `if` block: the backing card exists only with `with_card`
- The `fit` that names the card stands under the same condition in the folding
- An attached panel written as a `path` in the frame of its hinge, and on part of an edge with `from ... to`

## Program

Source: `examples/07-carton-with-options.odl`

```odl
--8<-- "examples/07-carton-with-options.odl"
```
