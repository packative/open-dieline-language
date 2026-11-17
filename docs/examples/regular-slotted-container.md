---
description: "A corrugated shipping case in the FEFCO 0201 style: board allowances from the material, eight flaps from one loop, a process block and a five-step folding."
---

# Regular Slotted Container

A corrugated shipping case: four walls, a glue flap, and four flaps at the top and at the bottom.

<figure class="odl-figure" markdown>
![Flat layout of the regular slotted container](../assets/figures/example-01-flat.svg)
<figcaption>Flat layout at the default parameter values. <span class="odl-legend-cut">Red</span>: cut.
<span class="odl-legend-crease">Blue, dashed</span>: crease. Drawn by the reference processor from the program below.</figcaption>
</figure>

## What It Shows

- Board allowances as expressions over `board.caliper`
- `for` over a list of panels: eight flaps from two statements
- `require`, `check` and a `process` block
- A folding with five steps and indexed hinge names such as `bottom[right]`

## Program

Source: `examples/01-regular-slotted-container.odl`

```odl
--8<-- "examples/01-regular-slotted-container.odl"
```
