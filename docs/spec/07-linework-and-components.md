---
description: "The draw statement for windows, holes, slits and tear lines; loops; conditions; reusable components."
---

# 7. Linework, components and control flow

## 7.1 Drawing lines

```
draw = "draw" kind name [ "in" panel ] "=" shape [ "at" point [ "rotate" angle ] ] [ attributes ]
```

`draw` adds linework that is not a panel outline: windows, holes, slits, tear lines,
relief scores and annotations.

```odl
draw cut window in front = rect(48mm, 48mm, round: 5mm, origin: center) at front.center
draw cut hang_hole in header = slot(32mm, 8mm) at header.center
draw perf(cut: 3mm, tie: 1mm) tear_line in front = path {
  move (0mm, 95mm)
  line to (front.width, 95mm)
}
```

- With `in`, the shape and `at` are read in that panel's frame (5.1) and the line belongs
  to that panel. It moves with the panel when the blank folds.
- Without `in`, the shape is read in the piece frame and belongs to the piece.
- `at` moves the shape's origin to the point; `rotate` turns it about its origin first.

**Closed cut shapes remove material.** A closed shape drawn with `cut` is subtracted from
the panel named by `in`, or from every panel of the piece it overlaps when there is no
`in`. Inside a panel it makes a hole; across the outline it makes a notch. The part of the
shape that lies outside the panel is discarded. A shape that cuts a panel into two
separate regions is an error (E306).

**Open cut paths are slits.** They do not remove material and MUST stay inside the panel.

Other kinds are drawn as given and do not change any outline.

## 7.2 Loops

```
for = "for" NAME "in" ( expr ".." expr | list ) "{" { geometry-statement } "}"
```

```odl
for i in 0..vents - 1 {
  draw cut vent[i] in back = circle(6mm) at back.center + ((i - (vents - 1) / 2) * 12mm, 0mm)
}
```

**Over a range.** Both bounds are integers and inclusive. The body runs once per value,
in order; when the upper bound is below the lower bound it does not run. Bounds are
evaluated once, before the first pass.

**Over a list.** The body runs once per item, in order. The items are usually panels, so
that the same flap or feature is put on several of them:

```odl
for w in [front, right, back, left] {
  panel top[w]: flap = extend(W / 2, inset: 3mm) on w.top
  panel bottom[w]: flap = extend(W / 2, inset: 3mm) on w.bottom
}
```

This declares `top[front]`, `top[right]`, ... and `top` as the list of all four. A list
may also hold numbers, lengths, points or tuples of values for the body to use.

A processor MAY refuse loops of more than 10 000 passes (E240). Entities declared in a
loop body MUST carry an index (2.7) that is different in each pass: the loop variable,
or an expression of it.

## 7.3 Conditions

```
if = "if" expr "{" { geometry-statement } "}" [ "else" ( if | "{" { geometry-statement } "}" ) ]
```

```odl
if opening == tear {
  draw perf(cut: 3mm, tie: 1mm) tear_line in front = path { move (0mm, 95mm) line to (L, 95mm) }
}
```

The condition is a `bool`. Only the taken branch is evaluated. Because the fold graph may
change with a condition, a folding that names a panel which does not exist for the
current parameter values skips that panel with a warning (W410) instead of failing.

## 7.4 Components

A component is a reusable group of panels and linework with its own parameters.

```
component = "component" NAME "(" [ parameters ] ")" [ "on" NAME ] "{" { geometry-statement | export } "}"
export    = "export" NAME { "," NAME }
use       = "use" name ":" call "on" edge
```

```odl
component tuck_closure(depth: length, tuck: length = 15mm, corner: length = 3mm) on edge {
  panel lid: closure = extend(depth) on edge
  panel tuck: tuck = extend(tuck, inset: 0.5mm, round: corner) on lid.outer
  export lid, tuck
}
```

```odl
use top: tuck_closure(W, tuck: 14mm) on back.top
```

- A component parameter has a type and may have a default. Parameters without a default
  MUST be supplied by `use`.
- The name after `on` in the header stands for the edge the component is attached to.
  Inside the body it is an edge like any other.
- The body sees only its parameters, its own declarations and the attachment edge. It
  cannot read parameters, materials or panels of the design; pass what it needs.
- `export` lists the entities that are visible from outside, as `<instance>.<name>`:
  `top.lid`, `top.tuck`, `top.lid.outer`. Everything else is private.
- A component MAY use other components. Use MUST NOT be recursive (E241).
- Entities created by an instance belong to the piece of the edge it is attached to.

Components are the unit of reuse for closures, locks, handles and inserts, and the unit a
standard library is built from.
