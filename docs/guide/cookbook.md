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

`inset`, `taper`, `round` and `chamfer` take one value for both sides or a pair. The
first value is for the left end of a horizontal hinge, or the bottom end of a vertical
one: `taper: (8deg, 20deg)` is left 8°, right 20°.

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
Coordinates inside `in <panel>` start at the panel's lower-left corner.

```odl
draw perf(cut: 3mm, tie: 1mm) tear_line in front = path {
  move (0mm, 95mm)
  line to (front.width, 95mm)
}
draw half_cut(side: outside, depth: 50%) relief in back = path {
  move (0mm, 95mm)
  line to (back.width, 95mm)
}
```

## Several Tabs on One Edge

`from ... to` attaches a panel to part of an edge, measured from its left or bottom end.

```odl
for i in 0..2 {
  panel tab[i]: lock = extend(8mm, taper: 10deg) on wall.top from 20mm + i * 60mm to 50mm + i * 60mm
}
```

## Tab and Slot

Draw the slot as a slit, then state in the folding that the tab passes through it.

```odl
draw cut slot_line in base = path {
  move (20mm, 10mm)
  line to (52mm, 10mm)
}
```

```odl
join lock catch: tab through slot_line { clearance: 1mm }
```

## Bridges and Nicks

```odl
nick front.bottom @ 50% { width: 0.4mm }
draw cut(bridges: 2, bridge_width: 0.5mm) window in front = rect(40mm, 40mm, origin: center) at front.center
```

## A Note on the Drawing

```odl
text glue_note in glue_flap = "GLUE" at glue_flap.center { height: 3mm }
```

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

## An Option That Changes an Outline

Put the segments that depend on the option in a block inside the path. The outline is
written once.

```odl
panel front: wall = path {
  move (0mm, 0mm)
  line to (L, 0mm)
  line to (L, H)
  if closure == tuck {
    line to (L - 3mm, H + T)
    line to (3mm, H + T)
  }
  line to (0mm, H)
  close
}
```

## An Optional Piece

```odl
if with_lid {
  piece lid {
    panel top = rect(L + 2mm, W + 2mm)
  }
}
```

A fit that names the lid goes in an `if with_lid { ... }` inside the folding.

## A Rigid Box: Board and Wrap

Draw the board. The wrap is derived from it: same panels, a turn-in on every free edge,
mitred corners.

```odl
piece board {
  panel top = rect(L, W)
  panel front: wall = extend(H) on top.bottom as score
  panel back: wall = extend(H) on top.top as score
  panel left: wall = extend(H) on top.left as score
  panel right: wall = extend(H) on top.right as score
}

wrap cover on board {
  face: outside
  turn_in: 15mm
  corner: mitre
}
```

## Let the Processor Place a Slot

State that the tab meets the slot and leave the position free. This needs a Level 3
processor.

```odl
free slot_x: length = L - 2mm in L - 10mm..L

draw cut slot in base = path {
  move (slot_x, 10mm)
  line to (slot_x, 10mm + tab_w)
}

relate mate(tab, slot) in erect
```

## A Reusable Closure

A component has its own parameters and attaches to an edge. Only exported parts are
visible from outside, as `top.lid` and `top.tuck`.

```odl
component tuck_closure(depth: length, tuck_depth: length = 15mm) on edge {
  panel lid: closure = extend(depth) on edge
  panel tuck: tuck = extend(tuck_depth, inset: 0.5mm, round: 3mm) on lid.outer
  export lid, tuck
}
```

```odl
use top: tuck_closure(40mm) on back.top
use bottom: tuck_closure(40mm) on back.bottom
```

## A Component That Is Not on an Edge

A component can take a panel and work on it.

```odl
component euro_hole(target: panel, width: length = 32mm) {
  draw cut hole in target = slot(width, 8mm) at target.center
  export hole
}
```

```odl
use hang: euro_hole(header)
```

## A Case from Two Halves

A component may draw half a blank: the lower half of every wall with the flaps below it.
Place it twice, the second copy upside down, and merge the halves of each wall into one
panel. The seam carries no line. A case with a different top and bottom uses two
components, one per half.

```odl
component half_case(L: length, W: length, H1: length, F: length) {
  panel p1: wall = rect(L, H1)
  panel p2: wall = extend(W) on p1.right
  panel f1: flap = extend(F, inset: (0mm, 3mm)) on p1.bottom
  panel f2: flap = extend(F, inset: 3mm) on p2.bottom
  export p1, p2, f1, f2
}
```

```odl
use lower: half_case(L, W, H / 2, W / 2) at (0mm, -H / 2)
use upper: half_case(L, W, H / 2, W / 2) at (0mm, H / 2) rotate 180deg mirrored
merge front: wall from lower.p1, upper.p1
merge side: wall from lower.p2, upper.p2
```

`rotate 180deg mirrored` turns the copy upside down and keeps left on the left. Inside
each copy, `p1.right` and `p1.bottom` are the copy's own right and bottom. After the
merges, `front ~ side` is the pair of creases `lower.p2` and `upper.p2`, on one line,
folded as one.

## A Catalogue Item Inside Another Design

A design in another file can be used like a component. Its parameters, with their
ranges and defaults, are the instance's parameters; everything it declares is exported.

```odl
odl 0.5
import "tray.odl" as trays

design telescope "Lid and base" {
  param L: length = 300mm
  param W: length = 200mm
  material board = corrugated { caliper: 3mm }
  piece base_blank { use b: trays.tray(L: L, W: W, H: 120mm) }
  piece lid_blank { use l: trays.tray(L: L + 2 * board.caliper, W: W + 2 * board.caliper, H: 40mm) }
}
```

## A Special Rule from Another System

A kind whose name starts with `x_` is passed through unchanged.

```odl
draw x_wave_rule(action: cutting, tool: "W12") wave in lid = path {
  move (0mm, 20mm)
  line to (80mm, 20mm)
}
```

## A Free Outline

When no shape function fits, write the outline as a path. For an attached panel the
path runs in the hinge frame, x along the hinge and y away from the parent, from
`(b, 0)` back to `(0, 0)`, where `b` is the hinge length.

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

## Rounded Corners in an Outline

`fillet` after a segment rounds the corner at its end. `0mm` keeps it sharp, so a
parameter can switch a corner.

```odl
panel tongue: lock = path {
  move (40mm, 0mm)
  line to (40mm, 12mm) fillet 3mm
  line to (0mm, 12mm) fillet 3mm
  line to (0mm, 0mm)
} on lid.outer
```

## Write One Side, Mirror the Other

```odl
group right_side {
  panel side: wall = extend(60mm) on base.right
  panel ear: glue = extend(55mm, taper: (10deg, 0deg)) on side.bottom
}
mirror left_side: right_side about axis(base.center, 90deg)
```

The copies are `left_side.side` and `left_side.ear`. A component instance is mirrored
with one word: `use lock_l: side_lock(12mm) on body.left mirrored`.

## Close an Outline with a Shared Run

A component can supply a run of boundary instead of a whole panel.

```odl
panel body: wall = path {
  move (0mm, 0mm)
  line to (120mm, 0mm)
  line to (120mm, 60mm)
  line to (0mm, 60mm)
  follow seam.run
  close
}
```

## Labels in Several Languages

```odl
param L: length = 300mm in 80mm..1200mm "Inner length" [ko: "내측 길이", ja: "内寸長さ"]
```

## Main Dimensions, Groups and Hidden Options

```odl
param H: length = 60mm in 30mm..150mm "Wall height" { role: height, group: "Size" }
param tabs: bool = true "Locking tabs" { group: "Options" }
param tab_width: length = 30mm "Tab width" { group: "Options", show_when: tabs }
output blank_length = bounds().width "Blank length"
```

## Values by Board Grade

```odl
param grade: enum(e_flute "E flute", b_flute "B flute") = e_flute
table board_data {
  e_flute: { caliper: 1.5mm, allowance: 1.5mm }
  b_flute: { caliper: 3mm, allowance: 3mm }
}
let a = board_data[grade].allowance
```

## A Value Drawn at Its Limit

A flap no taller than the wall it closes. The value given stays as it is; the design is
drawn with the limit, and the processor warns (W201) while they differ (3.3):

```odl
param H1: length = 60mm in 20mm..400mm "Wall height"
param H2: length = 40mm in 0mm..* drawn at min(H2, H1) "Flap height"
panel wall: wall = rect(120mm, H1)
panel flap: flap = extend(H2) on wall.top
```

A limit that names a computed value writes it out: `drawn at min(R, W / 2 - 3mm)`.

## A Drawing Without Board Thickness

Allowances written as multiples of `board.caliper` vanish when the system that evaluates
the design supplies a caliper of `0mm`: the drawing shows the nominal sizes (4.2). A
design that cannot be drawn so says it:

```odl
material board = carton { caliper: 0.5mm }
require board.caliper > 0mm "This tray needs the board thickness"
panel base: base = rect(L, W)
panel left: wall = extend(H - board.caliper) on base.left
```

## Choose a Closure by an Option

```odl
use top: (if closure == tuck then tuck_closure(40mm) else flap_pair(20mm)) on back.top
```

## A Dimension on the Drawing

```odl
dimension d_length = base.bottom.start to base.bottom.end { offset: -15mm, label: "L" }
```

## Fold Everything by Its Kind

```odl
folding erect {
  defaults: { crease: 90deg, score: 90deg, perf: 0deg }
  step "Fold up" { fold all to defaults }
  step "Seam" { fold glue_flap to 180deg }
}
```

## State What Must Hold

```odl
require W <= L "W is the shorter side"
check bounds().width <= 1020mm "Blank fits the press sheet"
check min_gap(cut, crease) >= 1.5mm "No cut close to a crease it does not meet"
```

In a folding, an edge join states that a tube or a corner closes:

```odl
join contact corner: left.right to front.left
```
