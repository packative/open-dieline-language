---
description: "A pillow pack with curved creases: path outlines with bulge arcs, panels attached to curved edges, a loop over panels and a three-step folding."
---

# Pillow Pack

Two panels glued into a flat sleeve, closed at each end by lens-shaped flaps on curved creases.

<figure class="odl-figure" markdown>
![Flat layout of the pillow pack](../assets/figures/example-05-flat.svg)
<figcaption>Flat layout at the default parameter values. <span class="odl-legend-cut">Red</span>: cut.
<span class="odl-legend-crease">Blue, dashed</span>: crease. Drawn by the reference processor from the program below.</figcaption>
</figure>

## What It Shows

- `path` outlines with `arc ... bulge` and named segments
- Panels attached to a curved edge
- A loop that declares `flap_a[front]`, `flap_a[back]`, ...
- Fold angles on curved creases: recorded as intent, with no folded shape defined

## Program

Source: `examples/05-pillow-pack.odl`

```odl
--8<-- "examples/05-pillow-pack.odl"
```
