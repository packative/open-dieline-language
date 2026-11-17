---
description: "A straight tuck end folding carton: a reusable closure component, a bool and an enum option, a window, vent holes, a tear line, a half cut, and two foldings."
---

# Tuck-End Carton

A folding carton with tuck closures at both ends. The figure shows the default options.

<figure class="odl-figure" markdown>
![Flat layout of the tuck-end carton](../assets/figures/example-02-flat.svg)
<figcaption>Flat layout at the default parameter values. <span class="odl-legend-cut">Red</span>: cut.
<span class="odl-legend-crease">Blue, dashed</span>: crease. Drawn by the reference processor from the program below.</figcaption>
</figure>

## What It Shows

- A `component` with exported parts, used twice
- `bool` and `enum` parameters with `if`
- `perf` and `half_cut` lines with arguments
- A `nick` on a cut edge
- Two foldings: erected, and glued flat for shipping

## Program

Source: `examples/02-tuck-end-carton.odl`

```odl
--8<-- "examples/02-tuck-end-carton.odl"
```
