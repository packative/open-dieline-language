---
description: "Frames, panels, attaching a panel to an edge, shape functions, paths, hinges, splits, selectors and geometry rules."
---

# 5. Panels and geometry

## 5.1 Frames

- **Piece frame.** Each piece has a right-handed frame: x to the right, y up, lengths in
  mm, angles counter-clockwise from the x axis. The drawing shows the `drawn_side` of the
  board (2.4).
- **Panel frame.** Each panel has a local frame, defined by how the panel is placed (5.3).
- **Current frame.** A coordinate tuple `(x, y)` is read in the current frame:
  the panel's frame inside the outline of a `panel` and inside `draw ... in <panel>`;
  the piece frame everywhere else. A selector such as `front.center` denotes a fixed
  position on the blank and is converted into the current frame automatically, so
  `front.center + (0mm, 10mm)` means "10 mm along the current y axis from the centre of
  `front`".

## 5.2 Panels

```
panel = "panel" name [ ":" role ] "=" shape [ "on" edge [ "as" kind ] | "at" point [ "rotate" angle ] ] [ attributes ]
```

A panel is a rigid region of the blank. Its outline is a simple closed curve. The
processor normalises every outline to counter-clockwise order.

The optional **role** says what the panel is for. Roles do not change geometry; checkers,
viewers and generators use them. Defined roles:

| Role | Meaning |
|---|---|
| `wall` | A side of the package body. |
| `base` | The bottom or top surface of a tray or lid. |
| `flap` | A closing flap of a case. |
| `closure` | A lid panel that closes an opening. |
| `tuck` | A flap that is tucked into the body. |
| `dust` | A dust flap under a closure. |
| `glue` | A flap or tab that is glued to another panel. |
| `lock` | A tab or tongue that locks into a slot. |
| `gusset` | A panel that folds in on itself. |
| `partition` | A divider or insert panel. |

Other role names are allowed.

## 5.3 Placing a panel

**Free panel.** Without `on`, the panel's frame is the piece frame moved to `at`
(default `(0, 0)`) and turned by `rotate` (default `0deg`).

```odl
panel front: wall = rect(L, H)
panel label = rect(40mm, 20mm) at (300mm, 0mm) rotate 90deg
```

**Attached panel.** With `on <edge>`, the panel hangs from an edge of a panel declared
earlier, and that edge becomes a hinge between the two (5.6). The edge is straight, or
one curved segment (an arc or a Bézier segment) for a curved crease:

```odl
panel right: wall = extend(W) on front.right
panel lid = extend(W) on back.top as perf_crease(cut: 4mm, crease: 4mm)
```

The frame of an attached panel is the **hinge frame**: its origin is the end point of the
parent edge (in the parent's counter-clockwise order), its x axis runs back along the
edge and its y axis points away from the parent. In this frame a straight hinge is the
segment from `(0, 0)` to `(b, 0)`, where `b` is the edge length, and the panel lies at
`y > 0`. For a curved edge the frame is built on its **chord**, the straight line between
its end points; `b` is the chord length, and the hinge is the curve itself, which runs
between the same two points.

The kind after `as` is the line kind of the hinge (chapter 6). The default is `crease`.

A panel MUST NOT overlap another panel of its piece in the flat blank (E302).

## 5.4 Shape functions

Closed shapes:

| Function | Shape | Origin |
|---|---|---|
| `rect(w, h, round: r, chamfer: c, origin: corner)` | Rectangle. `round` or `chamfer` treats all four corners. | Lower-left corner; `origin: center` puts it at the centre. |
| `circle(d)` | Circle of diameter `d`. | Centre. |
| `ellipse(w, h)` | Ellipse. | Centre. |
| `slot(w, h)` | Obround: a `w` × `h` rectangle with semicircular ends on the shorter sides. | Centre. |
| `polygon(n, d)` | Regular polygon, `n` sides, circumscribed diameter `d`, one vertex on the +y axis. | Centre. |
| `path { ... }` | Any outline (5.5). | As written. |

Attached shape, valid only with `on`:

| Function | Shape |
|---|---|
| `extend(depth, inset: i, taper: a, round: r, chamfer: c)` | A flap over the full hinge, `depth` deep. The hinge MUST be straight (E303); a panel on a curved edge takes a `path`. |

`extend` in the hinge frame, with hinge length `b`:

- `inset` moves each side in from the end of the hinge by `i` (default 0).
- `taper` leans each side inward by angle `a` from the perpendicular (default `0deg`); a
  negative taper flares the flap.
- `round` rounds, and `chamfer` cuts, the two outer corners (default 0). Only one of the
  two may be given.
- `inset`, `taper`, `round` and `chamfer` take one value for both sides or a pair
  `(a, b)`: `a` for the side at local `x = 0`, `b` for the side at local `x = b`.
- The resulting outline MUST be simple; a taper or radius too large for the depth is an
  error (E303).

The edges of an `extend` panel are named `base` (the hinge), `side_b` (at `x = b`),
`outer` and `side_a` (at `x = 0`), in counter-clockwise order.

## 5.5 Paths

```
path     = "path" "{" { command } "}"
command  = "move" point
         | "line" "to" point options
         | "arc" "to" point ( "radius" length | "bulge" number ) [ "cw" | "ccw" ] [ "large" ] options
         | "curve" "to" point "via" point "," point options
         | "close" options
options  = [ "as" NAME ] [ "kind" kind ]
```

- `move` sets the start. A path has exactly one `move`, first.
- `line to` draws a straight segment to the point.
- `arc to` draws a circular arc. With `radius`, the arc turns `ccw` (default) or `cw`
  and is the shorter of the two candidates unless `large` is given. With `bulge`, the
  number is the tangent of a quarter of the included angle, positive for
  counter-clockwise.
- `curve to` draws a cubic Bézier segment with two control points.
- `close` draws a straight segment back to the start and makes the path closed. A path
  without `close` is open.
- `as` names the segment; the name is then an edge of the panel (5.8).
- `kind` sets the line kind of that segment (chapter 6). Without it, a segment of a panel
  outline is `cut`, or takes the kind of the hinge that lies on it.

When a `path` is the outline of an attached panel it is written in the hinge frame: it
MUST start at `(b, 0)` and end at `(0, 0)`, without `close`. The hinge closes it, along
the parent's edge, straight or curved.

```odl
panel tongue: lock = path {
  move (lid.outer.length, 0mm)
  line to (lid.outer.length - 4mm, 12mm) as flank
  arc to (4mm, 12mm) radius 40mm ccw as nose
  line to (0mm, 0mm)
} on lid.outer
```

## 5.6 Hinges

A hinge is a fold line shared by exactly two panels. There are three ways to get one:

1. **Attach.** `panel b = ... on a.edge` creates a hinge named like the attached panel.
2. **Declare.** `hinge` joins two panels that already share a boundary segment:

   ```odl
   hinge spine: cover ~ flap as crease
   ```

   The two outlines MUST share one straight segment, several collinear ones, or one
   curved segment, longer than the drawing `tolerance` (E304). This is the form the
   solved profile uses, and the way to close a ring of panels in the flat.
3. **Split.** `split` divides one panel along an open path into two:

   ```odl
   split fold_line: side along path {
     move (0mm, side.height / 2)
     line to (side.width, side.height / 2)
   } as crease into side_lower, side_upper
   ```

   The path is written in the frame of the panel being split. It is one straight
   segment or one curved segment and MUST run from boundary to boundary without touching
   the outline in between. The original name stops being a panel. The first new name is
   the part to the right of the path direction, the second the part to the left. Both
   keep the role of the original. Hinges and lines of the original go to the part they
   lie in; a hinge or line that the path crosses is an error (E308).

**Curved hinges.** A curved hinge is one circular arc or one cubic Bézier segment that
does not cross its own chord and has no inflection (E307). Board folded along a curved
crease does not stay flat. ODL records the crease and its fold angle; the folded shape
is outside the language (9.4).

Hinge attributes:

| Key | Type | Meaning |
|---|---|---|
| `angle` | angle | Default fold angle when no folding block sets one (9.2). |
| `relief` | length | Shortens the crease by this amount at each end, leaving a cut gap. |

A hinge has `.length` (along the line), `.chord` (straight distance between its ends),
`.start`, `.end`, `.kind` and `.curved`.

## 5.7 The fold graph

Panels and hinges of a piece form a graph. It MUST be connected: every panel of a piece
is reachable from every other through hinges (E305). A piece of one panel is valid. The
graph may contain cycles; chapter 9 says how they fold.

## 5.8 Selectors

A selector names a part of a declared entity. A selector that matches nothing, or more
than one thing, is an error (E220, E221). It is never resolved by guessing.

**Edges of a panel**

| Selector | Edge |
|---|---|
| `p.top`, `p.bottom`, `p.left`, `p.right` | The one straight edge of `p` whose outward normal points along +y, −y, −x, +x of the **piece frame**, within 1°. |
| `p.base`, `p.outer`, `p.side_a`, `p.side_b` | Edges of an `extend` panel (5.4). |
| `p.<label>` | A path segment named with `as`. |

The directional selectors depend on how the panel lies on the blank, not on how it was
built. They are the usual way to attach a panel.

**Properties**

| Selector | Value |
|---|---|
| `edge.length`, `edge.start`, `edge.end`, `edge.mid` | Length along the edge and points of an edge, in the owner's counter-clockwise order. |
| `edge.chord` | Straight distance between the ends of an edge; equal to `length` for a straight edge. |
| `edge @ t` | The point at `t` along the edge: a number or `%` is a fraction of its length, a length is a distance from its start. |
| `p.width`, `p.height` | Extent of the panel along its local x and y axes. |
| `p.center`, `p.origin` | Centre of the local bounding box; origin of the local frame. |
| `p.area` | Area of the panel, holes removed. |
| `p.inside`, `p.outside` | The two faces of the panel (9.6). |
| `p.piece` | The piece the panel belongs to. |
| `m.<attribute>` | A numeric or enum attribute of a material (4.3). |
| `c.<name>` | An exported entity of a component instance (7.4). |

## 5.9 Well-formed geometry

A processor MUST verify, for every piece:

1. every panel outline is closed and simple (E301);
2. panels do not overlap in the flat (E302);
3. every hinge lies on the boundary of both its panels (E304);
4. the fold graph is connected (E305);
5. linework drawn `in` a panel stays inside the piece (W310 when it does not).

## 5.10 Tolerance

Two points closer than the drawing `tolerance` are the same point. A processor uses it
when it matches shared boundaries, closes paths and compares lengths in checks. Resolved
coordinates are rounded to the drawing `precision`.
