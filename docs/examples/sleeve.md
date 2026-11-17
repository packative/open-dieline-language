---
description: "An open-ended sleeve with a window and a tear line: the smallest complete ODL design, with parameters, material, five panels and a folding."
---

# Sleeve

The smallest complete design. Four walls in a row and a glue flap, a window in the front, a tear line in the back, and one folding step.

<figure class="odl-figure" markdown>
![Flat layout of the sleeve](../assets/figures/example-00-flat.svg)
<figcaption>Flat layout at the default parameter values. <span class="odl-legend-cut">Red</span>: cut.
<span class="odl-legend-crease">Blue, dashed</span>: crease. Drawn by the reference processor from the program below.</figcaption>
</figure>

## What It Shows

- `param` with units and ranges
- `extend` panels attached with `on`
- `draw cut` for a window, `draw perf` for a tear line
- Coordinates inside a panel: x right, y up from its corner
- One `folding` with a glue `join`

## Program

Source: `examples/00-sleeve.odl`

```odl
--8<-- "examples/00-sleeve.odl"
```
