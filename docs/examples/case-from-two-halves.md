---
description: "A slotted case whose blank is drawn as two halves of one component: the second copy placed upside down in its own frame, and the halves of each wall merged into one panel."
---

# Case from Two Halves

A regular slotted case drawn the way many template libraries draw it: one component
holds the lower half of the blank, and the design places it twice. The walls are not
cut at the seam; each is one panel, merged from its two halves.

<figure class="odl-figure" markdown>
![Flat layout of the case from two halves](../assets/figures/example-10-flat.svg)
<figcaption>Flat layout at the default parameter values. The walls show no line where the halves meet. <span class="odl-legend-cut">Red</span>: cut.
<span class="odl-legend-crease">Blue, dashed</span>: crease. Drawn by an ODL processor from the program below.</figcaption>
</figure>

## What It Shows

- A free component placed twice, the second copy with `rotate 180deg mirrored`
- The instance frame: inside each copy, `p1.right` and `p1.bottom` are that copy's own
  right and bottom, however the copy lies on the blank
- `merge`: the two halves of each wall, and of the glue flap, become one panel; the seam
  carries no line
- Creases of the two halves that meet at the seam are runs of one hinge: `front ~ right`
  folds both
- Flaps named through their instance in a folding: `lower.f2`, `upper.f1`

## Program

Source: `examples/10-case-from-two-halves.odl`

```odl
--8<-- "examples/10-case-from-two-halves.odl"
```
