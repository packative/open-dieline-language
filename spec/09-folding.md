# 9. Folding

A folding says how the flat blank becomes the package: which hinge folds, by what angle,
in which step, and which faces end up joined. It is optional. A design without one is a
complete, manufacturable dieline; a design may also have several, for example one for
the erected pack and one for the glued blank folded flat for shipping.

```
folding = "folding" NAME [ STRING ] "{" { attribute | step | join | fit } "}"
step    = "step" [ STRING ] "{" { fold | attribute } "}"
fold    = "fold" hinge { "," hinge } "to" angle
join    = "join" type NAME ":" face "to" face [ attributes ]
fit     = "fit" piece relation piece [ attributes ]
```

```pdl
folding erect "Erect and close" {
  base: front
  step "Form the tube" {
    fold right, back, left, glue_flap to 90deg
  }
  join glue seam: glue_flap.outside to left.inside
  step "Close the bottom" {
    duration: 1.5s
    fold right_bottom, left_bottom to 90deg
  }
}
```

## 9.1 Attributes of a folding

| Key | Type | Default | Meaning |
|---|---|---|---|
| `base` | panel, or list of panels | first panel of each piece | The panel that stays still. At most one per piece. |
| `tolerance` | length | 1.5 × caliper + 0.5 mm | How far apart two faces may be and still count as joined (9.6). |

## 9.2 Steps and folds

- Steps run in source order. A step has an optional label and a `duration` (default
  `1s`) for animation.
- `fold` names one or more hinges and the angle they reach at the end of the step. A
  hinge created by attaching a panel is named like that panel (5.6), so `fold right to
  90deg` folds the hinge that `right` hangs from.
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

## 9.4 Kinematics

The reference model treats the board as having no thickness.

1. For each piece, build the **fold tree**: a breadth-first traversal of the fold graph
   from the base panel, visiting hinges in declaration order. Hinges not in the tree are
   **closing hinges**.
2. Let `z_in` be the unit normal of the flat blank on its inside face: toward the viewer
   when `drawn_side` is `inside`, away otherwise. For a tree hinge with unit direction
   `u`, let `n` be the unit vector in the blank, perpendicular to `u`, pointing into the
   panel farther from the base. Let `s` be the sign of `(u × n) · z_in`.
3. A fold angle `θ` rotates that panel, and everything behind it in the tree, about the
   hinge line by `s·θ` (right-hand rule about `u`).
4. Rotations compose along the tree, from the base outward.
5. Closing hinges are not driven. A `fold` that names one states the angle it must have;
   a Level 2 processor verifies it (E420).

**Board thickness.** Real board bends around a radius. A processor MAY show each fold as
an arc with inner radius `bend_radius` (4.2), so that a 180° fold leaves a gap of twice
that radius between the inside faces. This is a presentation of the same folding and
MUST NOT change the flat geometry or the meaning of an angle.

**Fold direction and kinds.** A `half_cut` hinge is meant to fold away from the cut
face, and a `crease` away from its bead: with the default `side: outside`, toward the
inside (positive angles). A fold of more than 15° the other way SHOULD be reported
(W420).

## 9.5 Joins

A join states that two faces lie against each other.

```pdl
join glue seam: glue_flap.outside to left.inside { adhesive: "hot melt" }
join tuck top_lock: top.tuck.outside to front.inside
```

| Type | Meaning |
|---|---|
| `glue` | The faces are bonded with adhesive. |
| `tuck` | A flap is pushed in behind a panel and held by friction. |
| `lock` | A tab or tongue is held in a slot or behind an edge. |
| `contact` | The faces touch without holding each other. |

- A face is `panel.inside` or `panel.outside`. The two faces state the layering: which
  panel lies on which side of the other.
- A join takes effect at the end of the step written before it, or at the start when no
  step comes before it. From then on it holds at the end of every later step.
- The name of a join is local to its folding.

| Key | Type | Meaning |
|---|---|---|
| `adhesive` | string | Adhesive type, for `glue`. |
| `area` | name | A `glue_area` line (6.3) that outlines where the adhesive goes. |
| `permanent` | bool | `false` for a join the user opens and closes. Default `true` for `glue`, `false` otherwise. |

## 9.6 Verifying a folding (Level 2)

At the end of each step a Level 2 processor verifies every join in effect:

1. the two panels are parallel within 1°;
2. the named faces point toward each other;
3. their distance is at most the folding `tolerance`;
4. their projections onto each other overlap in more than a point.

A join that fails is reported (E421) with the step and the measured distance. A
processor SHOULD also report panels that pass through each other in the final state
(W422), apart from panels in a join.

Joins and closing hinges are what make a folding checkable: a tube closes only if the
panel sizes, the angles and the seam agree.

## 9.7 Fitting pieces

A design of several pieces states how they go together.

```pdl
fit lid sits_on tray { open: 0 }
```

The first piece moves; the second stays.

| Relation | Meaning |
|---|---|
| `sits_on` | The moving piece is placed over the target and comes off by lifting. |
| `slides_into` | The moving piece slides into the target, like a drawer into a sleeve. |
| `inside` | The moving piece lies inside the target (an insert, a divider). |
| `laminated_onto` | The moving piece is glued flat onto the target (a wrap, a liner). |
| `next_to` | The pieces are shown side by side and do not touch. |

| Key | Type | Default | Meaning |
|---|---|---|---|
| `open` | number | 0 | 0 is closed, 1 is fully apart. |
| `travel` | length | by processor | How far the moving piece travels between closed and open. |

The fit is applied after the last step. The processor computes the placement from the
relation and the folded shapes: for `sits_on`, the base panels of the two pieces are
parallel and centred on each other with their inside faces toward each other, at the
distance where the moving piece rests on the target. Exact placement rules for each
relation are an open item of this draft (see `ROADMAP.md`).
