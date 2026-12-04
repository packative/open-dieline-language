---
description: "Foldings: steps, signed fold angles, the reference kinematics, joins between faces, edges and tabs with their verification, and fitting pieces together."
---

# 9. Folding

A folding says how the flat blank becomes the package: which hinge folds, by what angle,
in which step, and what ends up joined. It is optional. A design without one is a
complete, manufacturable dieline; a design may also have several, for example one for
the erected pack and one for the glued blank folded flat for shipping.

```
folding = "folding" NAME [ string ] "{" { attribute | step | join | fit | if } "}"
step    = "step" [ string ] "{" { fold | attribute | if } "}"
fold    = "fold" hinge { "," hinge } "to" angle
join    = "join" type NAME ":" operand ( "to" | "through" ) operand [ attributes ]
fit     = "fit" piece [ "[" index "]" ] relation piece [ "[" index "]" ] [ attributes ]
```

```odl
folding erect "Erect and close" {
  base: front
  step "Form the tube" {
    fold right, back, left, glue_flap to 90deg
  }
  join glue seam: glue_flap.outside to left.inside
  step "Close the bottom" {
    duration: 1.5s
    fold bottom to 90deg
  }
}
```

The name `default` is taken by the implicit folding (9.2). `if`, with `else` and
`else if`, inside a folding or a step chooses statements by a condition, as in 7.4.

## 9.1 Attributes of a folding

| Key | Type | Default | Meaning |
|---|---|---|---|
| `base` | panel, or list of panels | first panel of each piece | The panel that stays still. At most one per piece (E403). |
| `tolerance` | length | largest caliper of the design + 0.2 mm | How far apart two things may be and still count as joined (9.6). With a caliper of `0mm` (4.2) the default is 0.2 mm. |
| `defaults` | block | none | A fold angle per line kind, for `fold all to defaults` (9.2). |
| `verify` | bool | `true` | With `false`, the folding is a record, not a claim: closing hinges and joins are not verified (no E420, E421), fold direction is not checked (no W420), and every join is marked unverified. For foldings taken over from another system. |

## 9.2 Steps and folds

- Steps run in source order. A step has an optional label and a `duration` (default
  `1s`), a hint for tools that animate.
- `fold` names one or more hinges and the angle they reach at the end of the step. A
  hinge is named by its own name or as a pair of panels: `fold right to 90deg` and
  `fold front ~ right to 90deg` fold the same hinge when `right` was attached to `front`.
  A list stands for all its items: `fold top to 90deg` folds every `top[...]` (2.7).
- **Defaults by kind.** A folding may give an angle per line kind, and fold with it:

    ```odl
    folding erect {
      defaults: { crease: 90deg, score: 90deg, perf_crease: 90deg, perf: 0deg }
      step "Fold up" { fold all to defaults }
      step "Seam" { fold glue_flap to 180deg }
    }
    ```

    `all` stands for every hinge of the design that no other `fold` statement of this
    folding names, whether or not that statement is inside an `if` that is taken. A
    folding has at most one `fold all` (E401). Its target is `defaults`, which gives
    each hinge the angle of its kind (a kind without an entry stays flat), or one angle
    for all. `defaults` is a target only with `all`. A key of `defaults` is the name of
    a kind, without arguments: a design that folds some creases the other way declares
    them `crease(side: inside)` and folds them by name. Runs of different kinds between
    the same two panels fold as one (5.6): they take the angle that is largest in amount. This is how a library states
    its house rule once per design.
- For designs whose names were generated, for example by an importer, a hinge or panel
  can be named by position: `fold hinge_at((120, 45)) to 90deg`, `base: panel_at((60, 40))`
  (3.6). A saved folding then survives a re-import that renames things.
- Every hinge starts at `0deg`, flat. A hinge keeps its angle until a later step changes
  it. A hinge may be folded in several steps (pre-break to 180°, then back to 90°) but at
  most once per step (E401).
- During a step all its hinges move together; the angle of each changes linearly with
  time from its previous value to its target.
- The **final state** is the state after the last step.
- A design with no folding has an implicit folding named `default` with one step that
  brings every hinge to its `angle` attribute (5.6), or leaves it flat when it has none.
  A processor MAY propose angles for hinges that have none; it MUST then mark them as
  derived in the resolved dieline (11.3).

## 9.3 Angles

A fold angle is the angle between the two panels of a hinge, measured from flat.

- `0deg` is flat. The range is `-180deg..180deg` (E402 outside it).
- A **positive** angle turns the **inside** faces of the two panels toward each other.
  `90deg` is a box corner; `180deg` folds the panels flat with their insides together.
- A negative angle turns the outside faces toward each other.
- The sign does not depend on `drawn_side`, on which panel is the base or on the
  direction the hinge was drawn in.

## 9.4 Reference model

The reference model defines the positions that joins are verified against. It treats
the board as a surface without thickness. It is not a rendering model: how a tool shows
the folded package is outside the language (0.3).

1. For each piece, build the **fold tree**: a breadth-first traversal of the fold graph
   from the base panel, visiting hinges in declaration order. Hinges not in the tree are
   **closing hinges**.
2. Let `z_in` be the unit normal of the flat blank on its inside face: toward the viewer
   when `drawn_side` is `inside`, away otherwise. For a tree hinge, let `P` be its panel
   nearer the base and `C` the other. Let `n` be the unit vector in the blank,
   perpendicular to the hinge, pointing out of `P` at the hinge (the outward normal of
   `P`'s outline there). Let `u` be either unit direction of the hinge and `s` the sign
   of `(u × n) · z_in`.
3. A fold angle `θ` rotates `C`, and everything behind it in the tree, about the hinge
   line by `s·θ` (right-hand rule about `u`). The result does not depend on the choice
   of `u`.
4. Rotations compose along the tree, from the base outward.
5. Closing hinges are not driven. A `fold` that names one states the angle it must have;
   a Level 2 processor verifies it (E420).

**Curved hinges.** A fold angle on a curved hinge, of one segment or a chain (5.6), is a statement of intent: the angle
the designer wants between the two panels at the crease. ODL records it and defines no
folded shape for it. A panel that hangs from a curved hinge, and everything behind it in
the fold tree, has no position in the reference model.

**Board thickness.** The reference model has none. `caliper` and `bend_radius` (4.2) are
the data a tool has to work with. Two consequences for verification:

- Board allowances show as gaps. A wall drawn one caliper short so that the board fits
  ends one caliper away from where it meets its neighbour. The default folding
  `tolerance` allows for this.
- Which of two joined panels lies on which side of the other cannot be measured, since
  both lie in one plane. A join states it (9.5); a processor records it.

**Fold direction and kinds.** A hinge is meant to fold away from the face its tool
enters (6.1): with the default `side: outside`, toward the inside (positive angles). A
fold of more than 15° the other way SHOULD be reported (W420).

## 9.5 Joins

A join states that two things meet. There are three forms.

```odl
join glue seam: glue_flap.outside to left.inside { adhesive: "hot melt" }
join contact corner: left.right to front.left
join lock catch: tab through slot_line { clearance: 0.5mm }
```

| Form | Operands | States |
|---|---|---|
| Face join | `panel.inside` or `panel.outside`, `to`, a face of another panel | The two faces lie against each other. The faces also state the layering: which panel lies on which side of the other. |
| Edge join | an edge, `to`, an edge of another panel | The two edges lie along each other. This is how a design states that a tube or a corner closes. |
| Slot join | a panel (the tab), `through`, a `cut` line or closed `cut` shape drawn `in` a panel (the slot) | The tab passes through the slot. |

| Type | Meaning |
|---|---|
| `glue` | Bonded with adhesive. |
| `tuck` | A flap pushed in behind a panel and held by friction. |
| `lock` | A tab or tongue held in a slot or behind an edge. |
| `contact` | Touching without holding each other. |

A type is a word, not a declared name (2.6). Any type may be used with any form.
Operands that fit none of the three forms are an error (E422).

- A join takes effect at the end of the step written before it, or at the start when no
  step comes before it. From then on it holds at the end of every later step.
- The name of a join is local to its folding.
- A join between panels of different pieces is verified in the final state only, after
  the fits (9.7).

| Key | Type | Meaning |
|---|---|---|
| `adhesive` | string | Adhesive type, for `glue`. |
| `area` | name | A `glue_area` line (6.3) that outlines where the adhesive goes. |
| `permanent` | bool | `false` for a join the user opens and closes. Default `true` for `glue`, `false` otherwise. |
| `clearance` | length | For a slot join: how much longer the slot must be than the tab is wide where it passes. Default 0. |
| `tolerance` | length | Overrides the folding `tolerance` for this join. |

## 9.6 Verifying a folding (Level 2)

At the end of each step a Level 2 processor verifies every join in effect, with the
positions of the reference model and the tolerance `τ` of the join.

**Face join**

1. the two panels are parallel within 1°;
2. their inside normals are opposite when the two named faces are of the same kind
   (`inside` to `inside`, `outside` to `outside`), and equal when they differ;
3. the distance between their planes is at most `τ`, taken as the mean distance of the
   vertices of the second panel from the plane of the first;
4. their projections onto one plane overlap in an area of more than `τ²`.

**Edge join**

1. the two edges are parallel within 1°;
2. every point of the shorter edge is within `τ` of the line of the longer one;
3. they overlap, along their direction, over more than half the length of the shorter.

Lengths here are those of the edges as declared (5.8).

**Slot join.** Let S be the panel the slot is drawn in, and the slot's length the length
of an open slot line, or the longest extent of a closed slot shape.

1. the tab panel, in its position, crosses the plane of S: it has points on both sides
   of it, and meets it at an angle of more than 30°;
2. the segment in which the tab panel cuts the plane of S lies within `τ` of the slot,
   over its whole length;
3. the slot is at least as long as that segment, plus `clearance`.

A tab that does not reach S fails rule 1.

A join that fails is reported (E421) with the step and the measured values. A join that
involves a panel without a position in the reference model (9.4, curved hinges) is not
verified; it is recorded as unverified (W423).

A processor SHOULD also report two panels whose interiors cross each other in the final
state (W422). Panels that lie in one plane, and the two panels of a slot join, are not
reported.

**What verification proves.** That the panel sizes, the fold angles and the stated joins
agree to within the tolerance. It does not prove fit to better than that: an error
smaller than `τ`, by default about one caliper, passes. Thickness-exact checking needs a
model of the board and is left to tools.

## 9.7 Fitting pieces

A design of several pieces states how they go together.

```odl
fit lid sits_on tray { open: 0 }
```

The first piece moves; the second, the target, stays. A piece is the target of any
number of fits and moves in at most one (E405). Fits MUST NOT form a cycle. A relation
is a word, not a declared name (2.6).

| Relation | Meaning |
|---|---|
| `sits_on` | The moving piece is placed over the target and comes off by lifting: a lid on a tray. |
| `slides_into` | The moving piece slides into the target: a drawer into a sleeve. |
| `inside` | The moving piece lies in the target: an insert, a divider. |
| `laminated_onto` | The moving piece is glued flat onto the target: a wrap, a liner. |
| `next_to` | The pieces are shown side by side and do not touch. |
| `crosses` | The two pieces stand at an angle and pass through each other: interlocking dividers. |

| Key | Type | Default | Meaning |
|---|---|---|---|
| `open` | number | 0 | 0 is closed, 1 is fully apart. |
| `travel` | length | by relation | How far the moving piece travels between closed and open. |
| `offset` | point | `(0, 0)` | Shift of the moving piece in the plane of the target's base panel. |
| `turn` | angle | `0deg` | Rotation of the moving piece about the normal of the target's base panel. |
| `along` | `x`, `y` | by rule | Slide axis, for `slides_into`. |
| `face` | `outside`, `inside` | `outside` | Face of the target the moving piece is laminated onto. |
| `gap` | length | `20mm` | Distance between the pieces, for `next_to`. |
| `at` | list of two slits | required | For `crosses`: the slit of the moving piece, then the slit of the target. |
| `angle` | angle | `90deg` | For `crosses`: the angle between the two pieces, more than 0° and less than 180°. |
| `flush` | bool | `true` | For `crosses`: whether the two pieces must end level with each other. |

### Placement

Fits are applied to the final state, after the last step. Two definitions:

- The **base frame** of a folded piece is right-handed. Its origin is the centre of the
  base panel (5.8), its z axis the inside normal of the base panel, its x axis the x
  axis of the piece frame, and its y axis `z × x`.
- The **rim** of a piece is the largest z, in its base frame, of any point of the piece
  in the final state. It is 0 for a piece that does not rise from its base.

The closed placement puts the base frame of the moving piece M relative to that of the
target T. Like the reference model, it has no board thickness. `turn`, about the normal
through M's own origin, then `offset`, are applied afterwards, in T's base frame. The
placement a processor reports includes `turn` and `offset` and is the closed one,
whatever `open` says; joins between pieces are verified in the closed placement.

| Relation | Orientation of M | Origin of M in T's base frame | Opening direction | Default `travel` |
|---|---|---|---|---|
| `sits_on` | Turned 180° about T's x axis: the insides face each other. | `(0, 0, max(rim(T), rim(M)))` | +z of T | 1.25 × min(rim(T), rim(M)), at least 10 mm |
| `slides_into` | Same as T. | `(0, 0, 0)` | the slide axis of T, positive direction | extent of M along the slide axis |
| `inside` | Same as T. | `(0, 0, 0)` | +z of T | 1.25 × rim(T), at least 10 mm |
| `laminated_onto` | Same as T. | `(0, 0, 0)` | none | 0 |
| `next_to` | Same as T. | Beside T along +x, with `gap` between the bounding boxes of the two folded pieces, base planes level. | none | 0 |
| `crosses` | See below. | The roots of the two slits coincide. | along T's slit, from its root to its open end | the sum of the two slit lengths |

- **`sits_on`.** The lid rests on the rim of the tray when the tray is the taller piece,
  and on the surface the tray stands on when the lid is deeper. Turning M about T's x
  axis puts the edge of M that is at the top of its blank over the edge of T that is at
  the bottom of its blank. For the other way round, give `turn: 180deg`.
- **Slide axis.** With `along`, that axis of T's base frame. Without it: the one axis of
  T's base frame that no hinge of T's base panel is perpendicular to, so the open ends
  of a sleeve decide. If both axes qualify, or neither, `along` is required (E404).
- **`laminated_onto`.** The base panels coincide and M keeps its own folding, so a wrap
  follows the board it covers. A piece declared with `wrap` (5.12) is placed this way
  without a `fit`. `face` records the side; `open` has no effect.
- The position at `open: k` is the closed placement moved by `k × travel` in the opening
  direction.

**`crosses`.** Two flat pieces slotted into each other, as in a set of dividers. Each
has a **slit**: a straight open `cut` line that starts on the outline, its **open end**,
and stops inside the piece, at its **root** (E422 when a slit is not straight or does
not start on the outline).

- Placement. The root of M's slit lies on the root of T's slit. The two slits lie on one
  line and point opposite ways: from the common root, T's slit runs to T's open end and
  M's slit to M's open end. The plane of M contains that line and is the plane of T
  turned about it by `angle`, by the right-hand rule about the direction from the root
  to T's open end. The material of each piece beyond its root then stands in the slit of
  the other.
- Opening. M leaves along T's slit, toward T's open end.
- Verification (Level 2). Let `a` and `b` be the lengths of T's and M's slits, and `hT`,
  `hM` how far each piece extends along the slit line. The material of M beyond its
  root, `hM - b`, must fit in T's slit, and that of T in M's: `hM - b <= a + τ` and
  `hT - a <= b + τ`. With `flush: true`, both hold with equality within `τ`, so the
  pieces end level. A failure is E421.

A blank may be the moving piece of several `crosses` fits, and such fits may form a
cycle: this is what a grid of dividers is. The first fit that names a blank not yet
placed places it, whether it is the moving piece or the target; later fits between two
placed blanks are verified against their placements.

**Counted pieces.** A piece with `count: n` (2.5) is n blanks, `name[0]` to `name[n-1]`.
Their panels and hinges take the same index: `divider_panel[2]`. In a folding, a `fold`,
`base` or `join` that names such a panel or hinge without an index applies to every
copy; a join between panels of two counted pieces applies to every combination. An
index outside `0..n-1` is skipped with a warning (W410). A `fit` MUST name one blank by
its index (E205), except with `next_to`, where the copies are set out in a row.

A Level 2 processor SHOULD report pieces whose panels cross each other in the closed
placement (W422), apart from `laminated_onto` and `crosses`.
