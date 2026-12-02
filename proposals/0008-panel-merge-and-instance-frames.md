# Proposal 0008: Components that build part of a panel, and frames of placed instances (target: 0.5)

Status: accepted into draft 0.5. Where this text differs from the specification, the
specification holds. The open questions are decided as follows, each by the reasoning of
this proposal:

1. `merge` does not accept panels that a hinge joins (E315). Dropping a hinge silently
   would hide the mistake that two touching panels usually are; a converter that undoes
   a split writes the panel whole.
2. A design used as a component exports every entity it declares. A design has no
   `export` statement, and adding one would make the catalogue item and the reused part
   two texts again.
3. A reflected instance is evaluated as if not mirrored and reflected afterwards, so the
   order of value pairs in `extend` follows the instance as written. That is the order a
   reflected half needs.

Points this text leaves open, decided in the specification:

- The body of a design used as a component includes its `table` statements, which its
  geometry may read. A design with `free` or `relate` cannot be used as a component
  (E205): relations are solved per design.
- A `merge` in a group names panels of that group (E315), so that a `mirror` of the
  group can reflect it.
- The panels of a merge MUST NOT overlap (E302), and a union that surrounds an area it
  does not cover is E301: the new panel has one outline.
- A named edge keeps its name only when the whole of it lies on the new outline.
- Angles and the frame of nested instances follow the instance frame too.
- A design of the same file is not a component; only imported designs are.

The half-case example below tapered the glue flap at the seam, so its two halves touched
at a point only; it is corrected. The resolved dieline and its schema are unchanged.

## Motivation

Components (7.5) are the unit of reuse. An existing template library of about 500
parametric dielines was checked against them: 192 of its templates are built from
reusable sub-templates, 915 places in those templates insert one, and 101 different
sub-templates are inserted. Most of that reuse maps onto 7.5 as it stands: closures on
an edge, holes and slots in a panel, loose parts in a piece of their own, a choice
between sub-templates by an option, a sub-template repeated in a loop, any rotation and
either reflection. Three patterns do not.

**1. Half templates.** The most reused sub-templates draw half a blank: the lower half
of every wall, with the flaps below it. The template places the half twice, the second
copy reflected about the horizontal centre line of the walls, so every wall is made of
two halves that meet along a line with no tooling on it. The top and bottom halves can
differ (a tuck closure above, a crash-lock bottom below) while the walls stay one
piece of board. In the library checked, 28 sub-templates are used this way, in 77
templates; the most reused of them is inserted by 31 templates (the FEFCO 02xx
slotted cases), a half glue flap by 25. A glue flap made of two halves is the same
pattern on one panel.

In ODL a panel is declared whole. Two instances of a component can each declare half a
wall, but nothing makes the two halves one panel:

- a `hinge` between them tools the seam with a crease and lets the blank fold there;
- `untooled` is not a hinge kind, so the halves cannot be joined without tooling;
- without a hinge the fold graph is not connected (E305), and the walls fold as two
  loose plates.

The workaround is to cut the sub-template up differently: the walls in the design, each
closure a component on the edges it closes. That works (it is shown below), but it
gives up the unit the library has and is a redesign of every template that uses one,
not a port.

**2. Directional selectors in a turned instance.** A free instance (`use ... at p
rotate a mirrored`) is evaluated in a frame moved to `p` and turned by `a` (7.5). The
directional selectors `top`, `bottom`, `left` and `right` are defined by the axes "of
the piece frame" (5.8). The text does not say which frame that is inside the body of a
turned instance, and one reading makes components that use them break when they are
turned: a component that hangs a flap on `base.top`, placed with `rotate 90deg`, hangs
it on the edge that faces up on the blank, which is the instance's left edge. A `rect`
panel has no edge names besides the directional ones, so such a component cannot be
written so that it survives a turn. Sub-templates in the library checked are placed
turned by 90°, 180°, 270° or a computed angle at 80 places, and reflected about one or
both axes at about 400.

**3. A component that is also a catalogue item.** Nine sub-templates of the library are
also dielines of the catalogue in their own right; one tray is inserted by 19 other
templates. A component cannot be drawn alone, and its parameters have no range and no
label, so the catalogue item must be a second design that declares every parameter
again (range, label, translations) and passes each one to the component. The two lists
then drift.

## Proposed additions

### 1. `merge`: one panel from several

```text
merge front: wall from lower.p1, upper.p1
```

`merge NAME [: role] from PANEL, PANEL {, PANEL}` declares a panel whose region is the
union of the named panels.

- The panels MUST belong to one piece and be declared earlier. Their union MUST be one
  connected region whose outline is closed and simple (E301). Panels that touch only at
  points do not connect.
- The boundary the panels share disappears. It carries no line, and no hinge MAY join
  two of the merged panels (E315). A line drawn on it with `draw` stays a drawn line of
  the new panel.
- The role is the one given, else the role of the first panel. The frame of the new
  panel is the frame of the first panel (5.1), as for the parts of a `split`.
- The merged names stop being panels; a later reference to one is E200, as after a
  `split`. Their holes, drawn lines, texts and nicks belong to the new panel.
- Their hinges to other panels keep their names and now join the new panel. Two hinges
  that now join the same two panels are runs of one hinge (5.6) and MUST lie on one
  line (E304).
- Edges of the outline that lie on one straight line and carry no name are merged
  into one edge (5.2). A named edge keeps its name when it lies on the new outline and
  the name is not held by two of the merged panels.
- A `merge` MAY name exported panels of component instances, so a design can merge the
  halves two instances drew. It MAY stand in a group (5.11) and is reflected with it.

The solved profile (11.5) writes the merged panel as a free panel under its own name; it
holds no `merge`.

### 2. Placed instances are evaluated in their own frame

In 7.5, replace "Inside its body the piece frame is moved to `at` and turned by
`rotate`" by:

> The body of a free instance is evaluated in the **instance frame**: the piece frame
> moved to `at` and turned by `rotate`. Coordinates, the directional selectors `top`,
> `bottom`, `left` and `right` (5.8), `width` and `height`, and the hinge direction of
> 5.3 (and with it `start`, `end`, `@`, `from ... to` and the order of value pairs in
> `extend`) are taken in that frame. A selector that names an entity outside the body
> (a panel, edge or point passed as an argument) denotes the same place on the blank and
> is read in the instance frame. With `mirrored`, the body is evaluated as if not
> mirrored and the instance is reflected afterwards (as now).

So a component reads the same however it is placed: what it calls `top` is its own top.
Edge components are unchanged; the hinge frame already makes them independent of the
edge's direction, and their bodies SHOULD use the names of `extend` (`base`, `outer`,
`side_a`, `side_b`) rather than directional selectors.

### 3. A design used as a component

In 2.1, replace "Only components are imported; designs of the imported file are
ignored" by: "Components and designs are imported. An imported design may be used like
a free component (7.5)."

`use t: trays.tray(L: 300mm, W: 200mm)`, where `tray` is a design of the imported
file:

- The parameters of the instance are the design's parameters with their defaults. An
  argument outside a parameter's range is E201, as an override of the design would be.
- Each `material` of the design is a parameter of type `material` with the same name;
  its default is the material as the design declares it.
- The body is the design's geometry statements, `let`, `require` and `check`. The
  design MUST NOT declare a `piece` or a `wrap` (E205): its geometry is the implicit
  piece, which becomes part of the piece the instance stands in. `meta`, `drawing`,
  `process`, `output` and `folding` are not used.
- Every entity the design declares is exported, as `<instance>.<name>`. A design has no
  `export` statement.
- Use MUST NOT be recursive (E241), and `<design>.defaults.<parameter>` (3.9) applies.

The catalogue item and the reused part are then one text.

## Change to the grammar

```text
?geom_stmt: ... | split | merge | ...
merge: "merge" target [":" NAME] "from" expr ("," expr)+ attr_block?
```

`merge` is added to `any_name`. Parts 2 and 3 change no syntax.

## Change to the chapters

| Chapter | Change |
|---|---|
| 0 Overview | Level 1 lists `merge`. |
| 2.1 Files | Designs are imported too; an imported design may be used as a component (part 3). |
| 2.6 Names | `merge` declares an entity; the merged names stop being panels. |
| 5.1 Frames | A merged panel keeps the frame of its first panel. The instance frame (part 2). |
| 5.6 Hinges | A new section 5.13 `merge`, referred to from 5.6 next to `split`. |
| 5.11 Groups | `merge` may stand in a group and is reflected with it. |
| 7.5 Components | The instance frame (part 2); a design used as a component (part 3). |
| 11.5 Solved profile | A merged panel is written as a free panel; no `merge`. |
| 12 Diagnostics | New E315. |

### Codes

| Code | Raised when |
|---|---|
| E315 | A `merge` names panels of different pieces, panels whose union is not one connected region, or two panels that a hinge joins. |

## Examples

### Half templates

Before, with draft 0.4: the half template cannot be ported as one component. The case
is rebuilt from different parts: the walls in the design, each closure a component on
the four edges it closes.

```odl
odl 0.4

component glue_flap(width: length = 30mm, lean: angle = 15deg) on edge {
  panel flap: glue = extend(width, taper: lean) on edge
  export flap
}

component slotted_end(e1: edge, e2: edge, e3: edge, e4: edge,
                      long_depth: length, short_depth: length, slot: length = 6mm) {
  panel f1: flap = extend(short_depth, inset: (0mm, slot / 2)) on e1
  panel f2: flap = extend(long_depth, inset: (slot / 2, slot / 2)) on e2
  panel f3: flap = extend(short_depth, inset: (slot / 2, slot / 2)) on e3
  panel f4: flap = extend(long_depth, inset: (slot / 2, 0mm)) on e4
  export f1, f2, f3, f4
}

design rsc "Regular slotted case" {
  meta { standard: "FEFCO 0201" }
  param L: length = 400mm
  param W: length = 300mm
  param H: length = 400mm
  panel p1: wall = rect(L, H)
  panel p2: wall = extend(W) on p1.right
  panel p3: wall = extend(L) on p2.right
  panel p4: wall = extend(W) on p3.right
  use glue: glue_flap(30mm) on p1.left
  use top: slotted_end(p1.top, p2.top, p3.top, p4.top, W / 2, W / 2)
  use bottom: slotted_end(p1.bottom, p2.bottom, p3.bottom, p4.bottom, W / 2, W / 2)
}
```

After: the half template is one component, placed twice; the design merges the halves
of each wall and of the glue flap.

```text
odl 0.5

component half_case(L: length, W: length, H1: length, F: length,
                    slot: length = 6mm, glue: length = 30mm) {
  panel p1: wall = rect(L, H1)
  panel p2: wall = extend(W) on p1.right
  panel p3: wall = extend(L) on p2.right
  panel p4: wall = extend(W) on p3.right
  panel g: glue = path {
    move (0mm, 0mm)
    line to (0mm, H1)
    line to (-glue, H1)
    line to (-glue, glue * tan(15deg))
    close
  }
  hinge glue_fold: g ~ p1
  panel f1: flap = extend(F, inset: (0mm, slot / 2)) on p1.bottom
  panel f2: flap = extend(F, inset: (slot / 2, slot / 2)) on p2.bottom
  panel f3: flap = extend(F, inset: (slot / 2, slot / 2)) on p3.bottom
  panel f4: flap = extend(F, inset: (slot / 2, 0mm)) on p4.bottom
  export p1, p2, p3, p4, g, f1, f2, f3, f4
}

design rsc "Regular slotted case from two halves" {
  meta { standard: "FEFCO 0201" }
  param L: length = 400mm
  param W: length = 300mm
  param H: length = 400mm
  use lower: half_case(L, W, H / 2, W / 2) at (0mm, -H / 2)
  # reflected about the centre line of the walls: mirrored, then turned by 180 deg
  use upper: half_case(L, W, H / 2, W / 2) at (0mm, H / 2) rotate 180deg mirrored
  merge front: wall from lower.p1, upper.p1
  merge right: wall from lower.p2, upper.p2
  merge back: wall from lower.p3, upper.p3
  merge left: wall from lower.p4, upper.p4
  merge glue_flap: glue from lower.g, upper.g
  folding erect {
    base: front
    step { fold front ~ right, right ~ back, back ~ left, glue_flap ~ front to 90deg }
  }
}
```

The vertical creases of the two halves meet at the seam: after the merges, `front ~
right` is the pair of runs `lower.p2` and `upper.p2`, on one line, folded as one (5.6).
A case with a different top and bottom uses two components, one per half.

The upper instance uses `p1.right` and `p1.bottom` while it is turned and reflected; it
needs part 2 to mean its own right and bottom.

### Turned instances

```text
component flapped(w: length = 100mm, h: length = 50mm) {
  panel a = rect(w, h)
  panel b = extend(20mm) on a.top
  export a, b
}

design d {
  use r: flapped() at (0mm, 0mm) rotate 90deg
}
```

Today one reading hangs `r.b` on the edge of `r.a` that faces up on the blank (its
short side, 50 mm). With part 2 it hangs on the instance's top, which faces left on the
blank (its long side, 100 mm), as the component was written.

### A catalogue tray reused

Before: the tray is a component, and the catalogue item a second design that repeats
its parameters.

```odl
odl 0.4

component tray(L: length, W: length, H: length) {
  panel base: base = rect(L, W)
  panel front: wall = extend(H) on base.bottom
  panel back: wall = extend(H) on base.top
  panel left: wall = extend(H) on base.left
  panel right: wall = extend(H) on base.right
  export base, front, back, left, right
}

design tray_item "Tray" {
  param L: length = 300mm in 50mm..1200mm "Length" [ko: "길이", ja: "長さ"]
  param W: length = 200mm in 50mm..800mm "Width" [ko: "폭", ja: "幅"]
  param H: length = 80mm in 20mm..400mm "Height" [ko: "높이", ja: "高さ"]
  use t: tray(L, W, H)
}
```

After: one design; another file imports it and uses it in a piece of a two-piece box.

```text
odl 0.5

design tray "Tray" {
  param L: length = 300mm in 50mm..1200mm "Length" [ko: "길이", ja: "長さ"]
  param W: length = 200mm in 50mm..800mm "Width" [ko: "폭", ja: "幅"]
  param H: length = 80mm in 20mm..400mm "Height" [ko: "높이", ja: "高さ"]
  panel base: base = rect(L, W)
  panel front: wall = extend(H) on base.bottom
  panel back: wall = extend(H) on base.top
  panel left: wall = extend(H) on base.left
  panel right: wall = extend(H) on base.right
}
```

```text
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

## Not proposed

- **A component that declares pieces.** The library's multi-piece templates (lid and
  base, sleeve and tray, crossed sleeves) insert one sub-template per blank. A `piece`
  block around each `use` expresses them; no sub-template draws several blanks.
- **A priority between kinds where two parts draw the same line.** In the library, a
  few templates draw a cut and a crease on the same run from two sub-templates. In ODL
  the hinge says what the line is; there is nothing to arbitrate.
- **Implicit merging** of panels that share a boundary without a hinge. Two touching
  panels are more often a mistake than a seam; the merge is stated.
- **A frame for edge components** other than the hinge frame.

## Compatibility

- `merge` becomes a reserved word. A program that uses `merge` as a name must rename it.
- Part 2 fixes the meaning of directional selectors, `width`, `height` and hinge
  directions inside a turned or reflected free instance. A program that relied on the
  other reading changes its result; programs whose free instances are not turned, and
  all edge components, are unaffected.
- Part 3 gives imported designs a use; a file that imported a file only for its
  components is unaffected, because a design is used only when it is called.
- The solved profile is unchanged.

## Open questions

1. Should `merge` also accept panels joined by a hinge, and drop the hinge? That would
   let a converter undo a split; it would also hide mistakes.
2. In part 3, should a design used as a component export only what an `export`
   statement lists, as a component does?
3. Should the order of value pairs in `extend` (part 2) follow the instance frame for
   a reflected instance, or the blank? This text keeps "evaluated as if not mirrored,
   then reflected", which is the order a reflected half needs.
