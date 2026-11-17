---
description: "A counter display tray: one side written once and mirrored, a locking tab component with filleted corners on part of an edge, allowances from a table, labels in three languages, outputs, a dimension and folding by kind."
---

# Counter Tray

A one-piece display tray with glued corners and optional locking tabs. It uses most of
what draft 0.3 added.

<figure class="odl-figure" markdown>
![Flat layout of the counter tray](../assets/figures/example-06-flat.svg)
<figcaption>Flat layout at the default parameter values. <span class="odl-legend-cut">Red</span>: cut.
<span class="odl-legend-crease">Blue, dashed</span>: fold line. Drawn by the reference processor from the program below.</figcaption>
</figure>

## What It Shows

- `group` and `mirror`: the right side is written once, the left side is its reflection
- A component placed on part of an edge with `from ... to`, with `fillet` corners
- `table`: caliper and allowance by board grade
- Parameter labels in three languages, `role`, `group` and `show_when`
- `output` values and a `dimension`
- `defaults` with `fold all to defaults`

## Program

Source: `examples/06-counter-tray.odl`

```odl
--8<-- "examples/06-counter-tray.odl"
```
