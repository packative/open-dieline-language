---
description: "A glued tray with a bowed front lip: the fold is a curved hinge made of a chain of three tangent arcs, computed from the width and an end radius, and declared with split."
---

# Curved-Front Tray

A shelf tray whose front lip folds on a curve. One arc cannot be tight at the ends and
flat in the middle; a chain of three arcs can.

<figure class="odl-figure" markdown>
![Flat layout of the tray with a curved front](../assets/figures/example-09-flat.svg)
<figcaption>Flat layout at the default parameter values. <span class="odl-legend-cut">Red</span>: cut.
<span class="odl-legend-crease">Blue, dashed</span>: fold line. Drawn by an ODL processor from the program below.</figcaption>
</figure>

## What It Shows

- A curved hinge of several segments: three arcs that are tangent where they meet and bend to the same side
- The joints computed with `sin` and `cos`, so that the chain stays tangent for every width
- `split ... along` a chain: one panel becomes the base and the lip
- `.length`, `.chord` and `.curved` of the hinge in an `output` and in checks
- Panels attached to the edges that the split left: `base.top`, `base.left`
- A closed `draw cut` shape as a hang hole, under an option
- A fold on a curved hinge is recorded with its angle; the glued corners are verified

## Program

Source: `examples/09-curved-front-tray.odl`

```odl
--8<-- "examples/09-curved-front-tray.odl"
```
