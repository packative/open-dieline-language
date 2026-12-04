---
description: "Frames, panels, attaching a panel to an edge or to part of one, shape functions with exact formulas, paths, hinges, splits and merges, selectors and geometry rules."
---

# 5. Panels and geometry

## 5.1 Frames

- **Piece frame.** Each piece has a right-handed frame: x to the right, y up, lengths in
  mm, angles counter-clockwise from the x axis. The drawing shows the `drawn_side` of the
  board (2.4).
- **Panel frame.** Each panel has a frame for coordinates written inside it:
    - a **free panel**: the piece frame moved to `at` and turned by `rotate`. Its outline
      is written in this frame.
    - an **attached panel**: the piece frame moved, not turned, to the lower-left corner
      of the bounding box of the panel's outline as declared. x runs to the right and y
      up, as on the blank. Later cuts do not move the frame.
    - the parts of a `split` keep the frame of the panel that was split, and a merged
      panel keeps the frame of the first panel it names (5.13).
- **Hinge frame.** Used for one thing only: the `path` outline of an attached panel (5.5).
- **Instance frame.** The body of a free component instance is evaluated in the piece
  frame moved to the instance's `at` point and turned by its `rotate` angle (7.5).
  Inside the body, the instance frame takes the place of the piece frame everywhere in
  this chapter: coordinates, angles, the directional selectors, `width` and `height`,
  and the hinge direction. Instances inside instances compose their frames.
- **Current frame.** A coordinate tuple `(x, y)` is read in the current frame: the
  panel's frame inside `draw ... in <panel>`, `text ... in <panel>` and the path of a
  `split` of that panel; the frame given by 5.5 inside a panel outline; the piece frame
  everywhere else, including the `along` path of a `hinge`, or the instance frame inside
  the body of a free component instance. A selector such as
  `front.center` denotes a fixed position on the blank and is converted into the current
  frame automatically, so `front.center + (0mm, 10mm)` means "10 mm up from the centre
  of `front`". Once evaluated, a point is a position on the blank: a `let` that holds
  one denotes the same position wherever it is used later.

## 5.2 Panels

```
panel = "panel" name [ ":" role ] "=" shape [ attach | placement ] [ attributes ]
attach    = "on" edge [ "from" a "to" b ] [ "as" kind ]
placement = "at" point [ "rotate" angle ] [ "mirrored" ]
```

A panel is a rigid region of the blank. Its outline is a simple closed curve. The
processor normalises every outline to counter-clockwise order and merges consecutive
collinear segments that carry no name into one edge.

The optional **role** says what the panel is for. Roles do not change geometry; checkers,
viewers and generators use them. A role is a word, not a declared name (2.6). Defined
roles:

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

**Free panel.** Without `on`, the panel is placed at `at` (default `(0, 0)`) and turned
by `rotate` (default `0deg`). With `mirrored`, its shape is first reflected about its
own y axis (x becomes −x). The same holds for the placement of a `draw` (7.1); a `text`
moves with it but keeps its reading direction.

```odl
panel front: wall = rect(L, H)
panel label = rect(40mm, 20mm) at (300mm, 0mm) rotate 90deg
```

**Attached panel.** With `on <edge>`, the panel hangs from an edge of a panel declared
earlier, and that edge becomes a hinge between the two (5.6). The edge is straight, or
one curved segment (an arc or a Bézier segment) for a curved crease. A curved crease
made of several segments is declared with `hinge ... along` (5.6).

```odl
panel right: wall = extend(W) on front.right
panel lid = extend(W) on back.top as perf_crease(cut: 4mm, crease: 4mm)
```

The kind after `as` is the line kind of the hinge (chapter 6). The default is `crease`.

**Part of an edge.** `from a to b` attaches the panel to a part of the edge only. Both
values are positions along the hinge direction (below): a length is a distance from the
start of the edge, a number or `%` a fraction of its length. Several panels may hang
from one edge when their parts do not overlap (E312). The rest of the edge stays as it
was.

```odl
for i in 0..2 {
  panel tab[i]: lock = extend(8mm, taper: 10deg) on wall.top from 20mm + i * 60mm to 50mm + i * 60mm
}
```

**Hinge direction.** Every straight edge has a direction, fixed by how it lies on the
blank and not by how it was built. Inside the body of a free component instance, "left",
"right", "bottom", "top" and the x and y extents are read in the instance frame (5.1). Take the vector between its two end points: when its
x extent is at least its y extent, the direction runs **left to right**; otherwise it
runs **bottom to top**. The **start** of the edge is its left end, or its lower end;
the **end** is the other one. "First" and "second" in a pair of values (5.4),
`from ... to` positions and `@` (5.8) follow this direction. For a curved edge the
direction is that of its **chord**, the straight line between its end points. An edge
whose two end points coincide has no direction and cannot be a hinge (E307).

`from a to b` needs `0 <= a < b <= length` of the edge (E312).

A panel MUST NOT overlap another panel of its piece in the flat blank (E302). Two panels
overlap when their interiors share an area larger than the drawing `tolerance` times half
the perimeter of the smaller panel; touching along edges or at points is not overlap.

## 5.4 Shape functions

Closed shapes:

| Function | Shape | Origin |
|---|---|---|
| `rect(w, h, round: r, chamfer: c, origin: corner)` | Rectangle. `round` or `chamfer` treats all four corners; `r` and `c` are at most half the shorter side (E303). | Lower-left corner; `origin: center` puts it at the centre. |
| `circle(d)` | Circle of diameter `d`. | Centre. |
| `ellipse(w, h)` | Ellipse. | Centre. |
| `slot(w, h)` | Obround, `w` × `h` overall: a rectangle whose two shorter sides are replaced by semicircles. | Centre. |
| `polygon(n, d)` | Regular polygon, `n` sides, circumscribed diameter `d`, one vertex on the +y axis. | Centre. |
| `path { ... }` | Any outline (5.5). | As written. |

A rounded or chamfered rectangle keeps its four straight edges, so the directional
selectors (5.8) still apply.

Attached shape, valid only with `on` and only on a straight hinge (E303):

| Function | Shape |
|---|---|
| `extend(depth, inset: i, taper: a, round: r, chamfer: c)` | A flap over the hinge, `depth` deep. |

`inset`, `taper`, `round` and `chamfer` take one value for both sides or a pair
`(first, second)`: the first for the side at the start of the hinge, the second for the
side at its end (5.3). So on a horizontal hinge the pair is (left, right), on a vertical
one (bottom, top), on every edge of every panel.

**Construction.** Let `b` be the length of the hinge or of the attached part, `d` the
depth, `(i1, i2)` the insets, `(a1, a2)` the tapers. In coordinates `(s, v)`, `s` along
the hinge direction from its start and `v` perpendicular to it, away from the parent, the
outline is the quadrilateral

```
(i1, 0)   (b - i2, 0)   (b - i2 - d·tan a2, d)   (i1 + d·tan a1, d)
```

- `inset` moves each side in from the end of the hinge. The hinge is the base of the
  quadrilateral, from `(i1, 0)` to `(b - i2, 0)`; the inset parts of the parent's edge
  stay as they were.
- `taper` leans each side inward by its angle from the perpendicular. A negative taper
  flares the flap.
- `round` replaces each of the two outer corners by an arc of that radius, tangent to
  both edges. `chamfer` cuts each outer corner by that distance along both edges. Only
  one of the two may be given.
- The outline MUST be simple and its base longer than the drawing `tolerance` (E303).

The edges of an `extend` panel are named `base` (the hinge), `outer` (opposite it),
`side_a` (at the start of the hinge) and `side_b` (at its end).

## 5.5 Paths

```
path     = "path" "{" "move" point { item } [ "close" options ] "}"
item     = segment
         | "if" expr "{" { item } "}" [ "else" ( if-item | "{" { item } "}" ) ]
         | "for" NAME "in" ( expr ".." expr | list ) "{" { item } "}"
segment  = "line" "to" point options
         | "arc" "to" point ( "radius" length | "bulge" number ) [ "cw" | "ccw" ] [ "large" ] options
         | "curve" "to" point "via" point "," point options
         | "follow" path { "reversed" | "mirrored" | "rotate" angle }
options  = [ "as" NAME [ "[" expr "]" ] ] [ "kind" kind ] [ "fillet" length | "chamfer" length ]
```

- `move` sets the start. A path has exactly one `move`, first.
- `line to` draws a straight segment to the point.
- `arc to` draws a circular arc.
    - With `radius`: `ccw` (the default) turns to the left along the direction of travel,
      so the centre is on the left; `cw` turns to the right. Of the two arcs that fit,
      the shorter is taken unless `large` is given. The chord MUST NOT be longer than
      twice the radius (E303); when it is exactly twice, the arc is a semicircle and
      `large` has no effect.
    - With `bulge`: the number is the tangent of a quarter of the included angle,
      positive for counter-clockwise. `cw`, `ccw` and `large` MUST NOT be given (E303).
- `curve to` draws a cubic Bézier segment with two control points.
- `close` draws a straight segment back to the start and makes the path closed; when the
  path is already at its start, `close` adds no segment, a name on it is ignored, and a
  `fillet` or `chamfer` on it treats the corner between the last and the first segment. A path without `close` is open.
- `fillet r` rounds, and `chamfer c` cuts, the corner at the **end** of the segment,
  where it meets the next one (after `close`: the corner at the start point). The
  fillet is the arc of radius `r` tangent to both segments; the chamfer cuts each by
  `c`. `0mm` leaves the corner sharp, so one expression can switch a corner between
  round and sharp. The arc or bevel belongs to neither segment and has no name; it takes
  the kind of the segment it follows. Limits (E303 otherwise):
    - the corner is between a line and a line, or a line and an arc;
    - the segment is not the last of an open path, nor the last of the outline of an
      attached panel (the corners at the hinge stay sharp), nor directly before a
      `follow`;
    - what a segment loses to the corners at its two ends fits on it together.

    An edge keeps its declared extent, corner to corner: `length`, `@` and `from ... to`
    do not change when its ends are filleted. A panel attached to the whole of such an
    edge gets the straight part that remains as its hinge.
- `follow` appends another open path. The path is first run backwards if `reversed`,
  then reflected about the line through its own start and end if `mirrored`, then turned
  by `rotate`, then moved so that its start lies at the current point. Each option may
  appear once. Named segments of the followed path become edges of the panel; when the
  path comes from a component instance, as `<instance>.<label>`. Its segments keep their
  kinds and any fillets written inside it. This is how a design closes an outline with a
  run of boundary that a component supplies (7.5).
- `as` names the segment; the name is then an edge of the panel (5.8).
- **Blocks.** A path may hold `if` and `for` blocks whose bodies are segments, so that
  an option adds or removes part of an outline without a second copy of the path:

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

    - A block holds segments and blocks only. `move` and `close` stand outside every
      block; the grammar enforces this.
    - Conditions and loops follow 7.3 and 7.4: only the taken branch is evaluated, a
      range is inclusive, and a loop of more than 10 000 passes MAY be refused (E240).
      The loop variable is visible in the body. A block declares no `let`.
    - The path is the sequence of segments that remain, in order. Every rule of this
      section applies to that sequence: a `fillet` or `chamfer` treats the corner where
      its segment meets whichever segment follows it there, and the limits on corners
      are checked on the result (E303).
    - A segment named with `as` in a block is an edge only when its block is taken. A
      reference to it when it is not taken is E200.
    - A name given with `as` in a `for` block MUST carry an index that differs in each
      pass (2.7, E242): `line to p as tread[i]`.
    - The outline that results MUST be closed and simple like any other (E301).
- `kind` sets the line kind of that segment (chapter 6). Without it, a segment of a panel
  outline is `cut`, or takes the kind of the hinge that lies on it.

**Outline of an attached panel.** It is written in the **hinge frame**: a right-handed
frame with its origin at one end of the hinge, its x axis along the hinge and its y axis
pointing away from the parent. The path MUST start at `(b, 0)` and end at `(0, 0)`,
without `close` (E310); the hinge closes it, along the parent's edge, straight or curved.
`b` is the length of the hinge, of the attached part, or of the chord of a curved edge.
So that the frame is right-handed, its origin depends on the edge:

| Attached on | Origin at | x runs | y runs |
|---|---|---|---|
| a top edge | the left end | to the right | up |
| a right edge | the top end | down | to the right |
| a bottom edge | the right end | to the left | down |
| a left edge | the bottom end | up | to the left |

In general: the origin is the end point of the hinge in the parent's counter-clockwise
order, and x runs back along the edge.

```odl
panel tongue: lock = path {
  move (lid.outer.length, 0mm)
  line to (lid.outer.length - 4mm, 12mm) as flank
  arc to (4mm, 12mm) radius 40mm ccw as nose
  line to (0mm, 0mm)
} on lid.outer
```

## 5.6 Hinges

A hinge is a fold line shared by exactly two panels. Hinges have their own namespace
(2.6). There are three ways to get one:

1. **Attach.** `panel b = ... on a.edge` creates a hinge named like the attached panel.
2. **Declare.** `hinge` joins two panels that already share a boundary:

    ```odl
    hinge spine: cover ~ flap as crease
    ```

    `a ~ b` denotes the hinge between two panels. The two outlines MUST share one
    straight segment, several collinear ones, one curved segment, or a chain of
    tangent segments (see "Curved hinges" below), longer than the
    drawing `tolerance` (E304); the hinge is all of it. With `along <path>`, the hinge is
    that path instead, which MUST lie on the shared boundary; the rest of the shared
    boundary is left untooled. This is the form the solved profile uses, and the way to
    close a ring of panels in the flat.

    Shared boundary is matched with the drawing `tolerance` (5.10): two free edges
    that merely lie within the `tolerance` of each other count as shared, and a hinge
    without `along` takes them too. A program written by a converter from drawn lines
    SHOULD state `along` on every hinge.
3. **Split.** `split` divides one panel along an open path into two:

    ```odl
    split fold_line: side along path {
      move (0mm, 40mm)
      line to (side.width, 40mm)
    } as crease into side_lower, side_upper
    ```

    The path is written in the frame of the panel being split. It is one straight
    segment, one curved segment or a chain as a curved hinge allows, and MUST run from boundary to boundary without touching
    the outline in between. The original name stops being a panel. The first new name is
    the part to the right of the path direction, the second the part to the left. Both
    keep the role and the frame of the original. Hinges and lines of the original go to
    the part they lie in and keep their names; a hinge or line that the path crosses or
    ends on is an error (E308), and a path that does not run from boundary to boundary
    is E304. In the example, `side` hangs from its bottom edge.

The opposite of a split is a **merge** (5.13): one panel made of several that share
boundary. The shared boundary then carries no line, and the board does not fold there.

Once declared, a hinge can be referred to by its name or as `a ~ b` (5.8).

**Several runs between two panels.** Two panels may be joined by more than one hinge,
each with its own name, kind and `along` path: a crease, then a perforated run, then a
crease again, or two creases with a slit between them. The runs MUST lie on one straight
line (E304). They fold as one: a `fold` that names one of them
folds all, and two of them MUST NOT be given different angles in one step (E401).
`a ~ b` then denotes the set of runs; where a single hinge is needed, use a name. A
`hinge ... along` whose path lies wholly inside one existing hinge and leaves some of it
takes that part over, which is how a design changes the kind of a part of an attached
panel's hinge. Any other overlap of two runs, and a second hinge without `along`, is an
error (E304).

**A hinge on the edge of a hole.** The shared boundary may be the edge of a hole of one
panel: a panel that stands inside a window of another, hinged to its rim. The inner
panel is declared as a free panel and joined with `hinge`; the hole MUST have been cut
before the hinge is declared. Along the hinge, the cut line of the hole is `untooled`
(6.2): the hinge is the only tooling there.

**Curved hinges.** A curved hinge is one circular arc, one cubic Bézier segment, or a
**chain** of arcs, Bézier segments and straight segments. It is declared with
`hinge ... along` or `split`; an attached panel hangs from one segment. The rules
(E307 otherwise):

- consecutive segments of a chain are tangent where they meet, within 1°; a chain with
  a corner is two hinges;
- the hinge does not cross itself or its own chord;
- it has no inflection: every curved segment bends to the same side. Straight segments
  may stand anywhere in a chain;
- its two end points do not coincide.

```odl
# a tight arc, a flat arc, a tight arc; two arcs are tangent where they meet when
# the meeting point lies on the line through their centres
let r = 45mm                                   # radius of the end arcs
let a = 32deg                                  # angle an end arc turns through
let b = 6deg                                   # half the angle the middle arc turns through
let jx = r * (sin(a + b) - sin(b))             # where an end arc meets the middle arc
let jy = r * (cos(a + b) - cos(b))
let crease = path {
  move (0mm, 0mm)
  arc to (jx, jy) radius r ccw
  arc to (W - jx, jy) radius (W / 2 - jx) / sin(b) ccw
  arc to (W, 0mm) radius r ccw
}
hinge front_fold: base ~ front along crease
```

The **chord** of a curved hinge is the straight line from the start of its first
segment to the end of its last; the direction of the hinge (5.3) is that of its chord.
`.length` is the sum of the segment lengths, and positions with `@` run along the
chain. A chain of straight segments only is not a curved hinge: collinear runs are the
several runs of a straight hinge, above.

Board folded along a curved crease does not stay flat. ODL records the crease and its
fold angle; the folded shape is outside the language (9.4).

Hinge attributes:

| Key | Type | Meaning |
|---|---|---|
| `angle` | angle | Default fold angle when no folding block sets one (9.2). |
| `relief` | length | Shortens the tooled line by this amount at each end. The two ends are left untooled. Not used together with `along`. |

A hinge has `.length` (along the line), `.chord` (straight distance between its ends),
`.start`, `.end`, `.kind` and `.curved`, which is true when any segment is curved. A `split` takes the same attributes after its
names.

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
| `p.top`, `p.bottom`, `p.left`, `p.right` | The one straight edge of `p` whose outward normal points along +y, −y, −x, +x of the **piece frame**, within 1°; inside the body of a free component instance, of the instance frame (5.1). |
| `p.base`, `p.outer`, `p.side_a`, `p.side_b` | Edges of an `extend` panel (5.4). |
| `p.<label>` | A path segment named with `as`. |

The directional selectors depend on how the panel lies on the blank, not on how it was
built; inside a free component instance, on how it lies in the instance frame, so that
what a component calls `top` is its own top however the instance is placed (7.5). They are the usual way to attach a panel. Edges shorter than the drawing
`tolerance` are ignored.

**An edge keeps its identity.** A notch (7.1) or a panel attached to an edge (5.3) does
not change the edge: it is still one edge with one name, and its `length`, `start`,
`end`, `mid`, `@` and `from ... to` positions refer to its extent as declared. The new
edges that a cut makes have no name and are not matched by the directional selectors.

**Properties**

| Selector | Value |
|---|---|
| `edge.length`, `edge.start`, `edge.end`, `edge.mid` | Length along the edge and points of an edge. `start` and `end` follow the hinge direction of 5.3: left to right, or bottom to top. |
| `edge.chord` | Straight distance between the ends of an edge; equal to `length` for a straight edge. |
| `edge @ t` | The point at `t` along the edge from its `start`: a number or `%` is a fraction of its length, a length is a distance. |
| `p.width`, `p.height` | Extent of the panel's outline as declared, along the x and y axes of the piece frame, or of the instance frame inside the body of a free component instance. |
| `p.center`, `p.origin` | Centre of the bounding box of the outline as declared, in the piece frame; origin of the panel frame. |
| `p.depth` | For an attached panel: how far its outline as declared reaches from the chord of its hinge, away from the parent. Not defined for a free or a merged panel (E220). |
| `p.area` | Area of the panel as it is now, holes and notches removed. |
| `p.inside`, `p.outside` | The two faces of the panel (9.5). |
| `p.piece` | The piece the panel belongs to. |
| `a ~ b` | The hinge between panels `a` and `b` (E220 when there is none). |
| `m.<attribute>` | A numeric or enumerated attribute of a material (4.3). |
| `c.<name>` | An exported entity of a component instance (7.5). |

## 5.9 Well-formed geometry

A processor MUST verify, for every piece:

1. every panel outline is closed and simple: it neither crosses itself nor touches
   itself, not even at one point (E301). Spikes are removed first (item 5);
2. panels do not overlap in the flat (E302);
3. every hinge lies on the boundary of both its panels, the outline or the edge of a
   hole (E304);
4. the fold graph is connected (E305);
5. linework drawn `in` a panel stays inside the piece (W310 when it does not);
   a spike of an outline is removed, with a warning (W311). A spike is a run of
   consecutive segments, straight or curved, that leaves the outline at a point and
   comes back to within the drawing `tolerance` of that point, while every point of the
   run lies within the `tolerance` of another point of the run: it encloses no area.
   Its length does not matter;
6. a drawn line of a kind that can fold does not cross a `cut` line; ending on one is
   not crossing (W321).

## 5.10 Tolerance

Two points closer than the drawing `tolerance` are the same point. A processor uses it
when it matches shared boundaries, closes paths and compares lengths (3.5). Resolved
coordinates are rounded to the drawing `precision`.

## 5.11 Groups and mirror

```
group  = "group" NAME "{" { geometry-statement } "}"
mirror = "mirror" NAME ":" NAME "about" line
```

```odl
group right_side {
  panel ear: glue = extend(20mm, taper: (0deg, 10deg)) on body.right from 0mm to 30mm
  draw cut slot_line in ear = path { move (5mm, 10mm) line to (5mm, 22mm) }
}
mirror left_side: right_side about axis(body.center, 90deg)
```

A `group` is a namespace (2.6): inside it, its names are used bare; outside, they are
`<group>.<name>`, here `right_side.ear`. `split` is not allowed in a group (E205). A
`merge` (5.13) is: it names panels of the same group (E315) and is reflected with the
group.

`mirror` declares the reflection of a group about a line, as a new group: here
`left_side.ear` and `left_side.slot_line`. The line is an edge, or `axis(point, angle)`.
The source is a group, named bare or qualified.

What is reflected: every panel, declared hinge, drawn line, text, dimension and nick of
the group, merged panels included; every component instance in it, as
`<new>.<instance>.<name>`; every group nested in it.

- A panel of the group attached to a panel **outside** the group is attached to the
  reflection of its hinge, which MUST lie on one edge of that same outside panel
  (E313). So a body that is symmetric about the line gets the mirrored flap on its
  opposite edge.
- A line of the group drawn `in` a panel outside it is drawn, reflected, in that same
  panel; a closed cut is subtracted from it there.
- The reflected geometry is what counts afterwards: the frame of a reflected panel, its
  directional edges, `side_a` and `side_b`, and `from ... to` positions are those of the
  panel where it now lies (5.1, 5.3). Texts keep their reading direction.
- `inside` and `outside` do not swap: the mirror image is on the same face of the board.
- A hinge in the reflected group is named like its panel, as always (5.6).
- A group may be mirrored more than once, under different names. Inside a loop, group
  and mirror names carry an index.

## 5.12 Wraps

```
wrap = "wrap" NAME [ string ] [ "of" NAME ] "on" NAME "{" { NAME ":" value | geometry-statement } "}"
```

A wrap is a piece (2.5) whose panels are derived from another piece: the sheet that is
glued onto a board, as on a rigid box. `on` names the **covered piece**, which MUST be declared earlier and MUST NOT be a wrap itself (E314). `of` MAY name a
material for the sheet; without it the wrap has none, and nothing in its geometry needs
one.

```odl
wrap cover on board {
  face: outside
  turn_in: 15mm
  corner: mitre
}
```

| Key | Type | Default | Meaning |
|---|---|---|---|
| `face` | `inside`, `outside` | `outside` | The face of the covered piece the wrap is glued onto. |
| `turn_in` | length | required (E204) | Depth of the turn-ins. `0mm`: none, the wrap ends at the edges of the board. |
| `edges` | `all`, or a list of edges | `all` | The free edges of the covered piece that get a turn-in. |
| `corner` | `mitre`, `square` | `mitre` | How two turn-ins that meet at a corner are cut. |
| `corner_gap` | length | 1.5 × the caliper of the covered board | Distance kept between two turn-ins at a corner. |
| `allowance` | length | the caliper of the covered board for `outside`, `0mm` for `inside` | How much further out each hinge of the wrap lies, per fold, so that the sheet reaches round the board. |
| `hinge_kind` | kind | `score` | The kind of the wrap's hinges. |

On a board of caliper `0mm` (4.2) the defaults `corner_gap` and `allowance` are `0mm`.

**Panels.** The wrap has one panel for every panel of the covered piece, with the same
name, role and outline, and one hinge for every hinge, with the same name. Holes of the
covered piece are not copied. The panels are reached as `<wrap>.<panel>`.

**Allowance.** The first panel of the covered piece is the reference: its wrap panel
has the outline of the board panel, and its hinges lie where the board's do. Every
other hinge of the wrap, a turn-in hinge included, lies further out than the edge it
covers by `allowance` for every hinge between it and the reference panel, not counting
itself. "Further out" is measured at right angles to the hinge, away from its panel
nearer the reference. So a wall next to the reference is `allowance` deeper than the
board wall, and its side edges do not move; the panels beyond move with their hinges.
A processor MAY refuse an `allowance` above `0mm` on a covered piece whose geometry
makes this ambiguous: a curved hinge, several hinges between two panels, or hinges in a
ring (E240).

**Turn-ins.** Every edge of a wrap panel that covers a free edge of the board and is
listed in `edges` carries a turn-in: a panel of depth `turn_in`, hinged to that edge by
`hinge_kind`, with role `turn_in` and the hinge attribute `angle: 180deg`. It is reached
as `<edge>.turn_in`, for example `cover.front.bottom.turn_in`; on an edge without a
name it is reached through the directional selector of the edge when that is unique
(`cover.top.left.turn_in`), else as `edge<n>.turn_in`, where `n` counts the edges of the
outline from 1. With `face: inside` the angle is `-180deg`: the sheet turns over the
edge to the outside. A turn-in spans its edge; the corner rule then cuts its two sides.
An edge that is free in more than one run, and a curved edge, cannot carry a turn-in
(E314).

**Corners.** Where two turn-ins meet at a convex corner of the wrap, each is cut back
from the corner point. With `mitre`, the cut line of each is the bisector of the angle
between the two edges (45° at a square corner), moved into the turn-in, at right angles
to itself, by half of `corner_gap`; the hinge of the turn-in ends where the cut line
meets it. With `square`, the cut line is perpendicular to the edge at the corner point,
so that the area between the two turn-ins is empty, and `corner_gap` is not used. At a
concave corner the two turn-ins are cut along the bisector of the corner.

**Statements in the body** are geometry statements on the wrap, after it is derived: a
window, a thumb cut, a text. They name the wrap's panels without the wrap's name.

**In a folding.** A fold of a hinge of the covered piece folds the wrap's hinge of the
same name by the same angle. Turn-ins fold by their own angle, 180° unless a `fold`
names them. The wrap lies on the covered piece as by `laminated_onto` (9.7); it needs no
`fit` and MUST NOT be moved by one (E405).

A processor MUST report a wrap whose turn-ins overlap in the flat after the corner rule, or an entry
of `edges` that is not a free edge of the covered piece (E314), and SHOULD warn when a
turn-in is deeper than the panel it folds onto (W314).

In the resolved dieline a wrap is a piece with the property `covers`, the name of the
covered piece; its panels and hinges carry the names `<wrap>.<name>`. So that the solved
profile reads back, a piece may declare names that begin with its own name, as an
exception to 2.7. In the solved profile it is written as an ordinary `piece`, followed in
each folding by `fit <wrap> laminated_onto <piece>`.

## 5.13 Merge

```
merge = "merge" name [ ":" role ] "from" panel "," panel { "," panel } [ attributes ]
```

`merge` declares one panel whose region is the union of the named panels. It is how a
design joins parts that were drawn apart into one rigid panel: the lower and the upper
half of a wall, drawn by two instances of one component (7.5), or a glue flap made of
two halves.

```odl
component half_wall(L: length, H1: length, F: length) {
  panel wall: wall = rect(L, H1)
  panel flap: flap = extend(F) on wall.bottom
  export wall, flap
}
```

```odl
use lower: half_wall(300mm, 100mm, 50mm) at (0mm, -100mm)
use upper: half_wall(300mm, 100mm, 50mm) at (0mm, 100mm) rotate 180deg mirrored
merge front: wall from lower.wall, upper.wall
```

The upper instance is reflected about the line where the two halves meet, so its flap
hangs from the top of the wall. `front` is one panel, 300 mm by 200 mm, with a flap on
each end.

- The panels MUST be declared earlier and MUST belong to one piece. A panel MUST NOT be
  named twice, and no hinge MAY join two of the named panels (E315). A `merge` MAY name
  exported panels of component instances.
- The panels MUST NOT overlap (E302) and MUST be connected: every one shares with
  another of them a part of its boundary longer than the drawing `tolerance`, so that
  their union is one region. Panels that touch only at points do not connect (E315).
  The union MUST be bounded by one closed, simple outline (E301); an area that the
  panels surround and do not cover is not a hole of the new panel.
- The boundary the panels share disappears. It carries no line, also where an outline
  stated a kind on it. A line drawn on it with `draw` stays a drawn line, now of the new
  panel.
- The role is the one given, else the role of the first panel. The frame of the new
  panel is the frame of the first panel (5.1), as for the parts of a `split`. Its
  `width`, `height` and `center` are those of the union. It is not an attached panel,
  so it has no `depth` (E220).
- The named panels stop being panels (2.6); a later reference to one is E200. Their
  holes, drawn lines, texts and nicks belong to the new panel.
- Their hinges to other panels keep their names and kinds and now join the new panel.
  Two hinges that now join the same two panels are runs of one hinge (5.6) and MUST lie
  on one straight line (E304). They fold as one.
- **Edges.** A named edge (a path segment named with `as`, an edge of an `extend` panel)
  keeps its name when the whole of it lies on the new outline and no other of the named
  panels has an edge of that name. Every other name of an edge is dropped. Consecutive
  straight segments of the new outline that lie on one line and carry no name are then
  one edge (5.2), so the directional selectors find a whole side: `front.left` above is
  the left edge of both halves.
- A merge takes effect where it stands, like a cut (7.1): statements before it see the
  separate panels, statements after it the new one.
- In a group (5.11), a merge names panels of that group (E315) and is reflected with
  it.

The solved profile (11.5) writes a merged panel as a free panel under its own name, with
the outline of the union; it holds no `merge`.
