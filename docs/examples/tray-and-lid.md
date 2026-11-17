---
description: "A two-piece set, a glued-corner tray and a lift-off lid: two pieces of one material, notches on an edge, corner glue joins and a sits_on fit."
---

# Tray and Lid

Two blanks: a tray with glued corners and a lid that sits over it.

<figure class="odl-figure" markdown>
![Flat layout of the tray and lid](../assets/figures/example-03-flat.svg)
<figcaption>Flat layout at the default parameter values. <span class="odl-legend-cut">Red</span>: cut.
<span class="odl-legend-crease">Blue, dashed</span>: crease. Drawn by the reference processor from the program below.</figcaption>
</figure>

## What It Shows

- Two `piece` blocks
- Tapered glue ears with a pair of taper values
- A notch: a closed `cut` shape placed on an edge
- Eight glue joins and `fit lid sits_on tray`

## Program

Source: `examples/03-tray-and-lid.odl`

```odl
--8<-- "examples/03-tray-and-lid.odl"
```
