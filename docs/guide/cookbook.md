---
description: "Short recipes for common dieline tasks in ODL: windows, notches, hang holes, tear lines, half cuts, tapered and rounded flaps, loops, options, components, two pieces."
---

# Cookbook

Each recipe is a fragment that goes inside a `design`. Names such as `front` and `L`
stand for panels and parameters declared earlier.

## Board Allowance

Sizes that depend on the board are expressions over the material, not numbers.

```odl
material board = corrugated { flute: "B"  caliper: 3mm  grain: y }
let t = board.caliper
panel front: wall = rect(300mm + t, 150mm + 2 * t)
```

## Flap with Tapered Sides and Rounded Corners

```odl
panel dust: dust = extend(18mm, taper: 15deg, inset: 0.5mm) on side.top
panel tuck: tuck = extend(14mm, round: 3mm, inset: 0.5mm) on lid.outer
```

`inset`, `taper`, `round` and `chamfer` take one value for both sides or a pair, for the
two ends of the hinge. Which end is first depends on the edge; see the frame table in
[Core Concepts](../get-started/concepts.md).

## Window

A closed `cut` shape inside a panel is a hole.

```odl
draw cut window in front = rect(60mm, 40mm, round: 5mm, origin: center) at front.center
```

## Notch on an Edge

The same statement, placed on an edge. The part of the shape outside the panel is
discarded.

```odl
draw cut thumb in lid = circle(16mm) at lid.outer @ 50%
```

## Hang Hole

```odl
draw cut hang_hole in header = slot(32mm, 8mm) at header.center
```

## Tear Line and Relief Score

A perforated or half-cut line drawn into a panel does not make the panel fold.

```odl
draw perf(cut: 3mm, tie: 1mm) tear_line in front = path {
  move front.left @ 80%
  line to front.right @ 20%
}
draw half_cut(side: outside, depth: 50%) relief in back = path {
  move back.base @ 20%
  line to back.outer @ 80%
}
```

Edges run counter-clockwise around a panel, so a point at 80% of the left edge is
opposite a point at 20% of the right edge.

## A Hinge That Is Not a Plain Crease

```odl
panel lid: closure = extend(40mm) on back.top as perf_crease(cut: 4mm, crease: 4mm)
panel strip = extend(10mm) on body.right as half_cut(side: outside)
```

## The Same Flap on Several Panels

```odl
for w in [front, right, back, left] {
  panel top[w]: flap = extend(100mm, inset: 3mm) on w.top
}
```

This declares `top[front]`, `top[right]`, and so on. The bare name `top` is the list of
all four, which a folding can use: `fold top to 90deg`.

## A Row of Holes

```odl
for i in 0..3 {
  draw cut vent[i] in back = circle(6mm) at back.center + ((i - 1.5) * 12mm, 0mm)
}
```

## An Optional Feature

```odl
param window: bool = true "Die-cut window"
if window {
  draw cut opening in front = rect(40mm, 40mm, origin: center) at front.center
}
```

## A Choice Between Variants

```odl
param closure: enum(tuck, flaps) = tuck
if closure == tuck {
  panel lid: closure = extend(40mm) on back.top
} else {
  panel lid_a: flap = extend(20mm) on back.top
  panel lid_b: flap = extend(20mm) on front.top
}
```

## A Reusable Closure

A component has its own parameters and attaches to an edge. Only exported parts are
visible from outside, as `top.lid` and `top.tuck`.

```odl
component tuck_closure(depth: length, tuck: length = 15mm) on edge {
  panel lid: closure = extend(depth) on edge
  panel tuck: tuck = extend(tuck, inset: 0.5mm, round: 3mm) on lid.outer
  export lid, tuck
}
```

```odl
use top: tuck_closure(40mm) on back.top
use bottom: tuck_closure(40mm) on back.bottom
```

## A Free Outline

When no shape function fits, write the outline as a path. For an attached panel the
path runs in the hinge frame, from the far end of the hinge `(b, 0)` back to `(0, 0)`.

```odl
panel tongue: lock = path {
  move (40mm, 0mm)
  line to (36mm, 12mm)
  arc to (4mm, 12mm) radius 40mm ccw
  line to (0mm, 0mm)
} on lid.outer
```

## Two Pieces

```odl
piece tray "Tray" of greyboard {
  panel tray_base: base = rect(200mm, 140mm)
  panel tray_front: wall = extend(40mm) on tray_base.bottom
}
piece lid "Lid" of greyboard {
  panel lid_top: base = rect(203mm, 143mm)
  panel lid_front: wall = extend(25mm) on lid_top.bottom
}
```

A folding then says how they go together: `fit lid sits_on tray`. See
[Folding](folding.md).

## State What Must Hold

```odl
require W <= L "W is the shorter side"
check bounds().width <= 1020mm "Blank fits the press sheet"
```
