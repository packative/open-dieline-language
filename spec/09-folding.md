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
  90deg` folds the hinge that `right` hangs from. A list stands for all its items:
  `fold top to 90deg` folds every `top[...]` (2.7).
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

**Curved hinges.** The axis of a curved hinge is its chord, and its angle is measured
about the chord. Steps 2 to 4 apply with `u` along the chord. This places everything
behind the hinge. The two panels that meet at a curved hinge are not rigid: each bends
into a developable surface that follows the crease. A processor that shows the folded
shape SHOULD bend them; one that does not shows them flat, turned about the chord. Both
are conforming. The **sagitta** of the hinge, the largest distance between the curve and
its chord, bounds the difference between the two.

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

For a panel that borders a curved hinge, the tolerance of rules 1 and 3 is widened by
the sagitta of that hinge (and 1° becomes the angle that sagitta subtends over the
chord), because the reference model keeps a bent panel flat. A join that fails is
reported (E421) with the step and the measured distance. A
processor SHOULD also report panels that pass through each other in the final state
(W422), apart from panels in a join.

Joins and closing hinges are what make a folding checkable: a tube closes only if the
panel sizes, the angles and the seam agree.

## 9.7 Fitting pieces

A design of several pieces states how they go together.

```pdl
fit lid sits_on tray { open: 0 }
```

The first piece moves; the second, the target, stays. A piece is the target of any
number of fits and moves in at most one (E405). Fits MUST NOT form a cycle.

| Relation | Meaning |
|---|---|
| `sits_on` | The moving piece is placed over the target and comes off by lifting: a lid on a tray. |
| `slides_into` | The moving piece slides into the target: a drawer into a sleeve. |
| `inside` | The moving piece lies in the target: an insert, a divider. |
| `laminated_onto` | The moving piece is glued flat onto the target: a wrap, a liner. |
| `next_to` | The pieces are shown side by side and do not touch. |

| Key | Type | Default | Meaning |
|---|---|---|---|
| `open` | number | 0 | 0 is closed, 1 is fully apart. |
| `travel` | length | by relation | How far the moving piece travels between closed and open. |
| `offset` | point | `(0, 0)` | Shift of the moving piece in the plane of the target's base panel. |
| `turn` | angle | `0deg` | Rotation of the moving piece about the normal of the target's base panel. |
| `along` | `x`, `y` | by rule | Slide axis, for `slides_into`. |
| `face` | `outside`, `inside` | `outside` | Face of the target the moving piece is laminated onto. |
| `gap` | length | `20mm` | Distance between the pieces, for `next_to`. |

### Placement

Fits are applied to the final state, after the last step. Three definitions:

- The **base frame** of a folded piece has its origin at the centre of the base panel
  (5.8), its x and y axes along those of the piece frame, and its z axis along the
  inside normal of the base panel.
- The **rim** of a piece is the largest z, in its base frame, of any point of the piece
  in the final state. It is 0 for a piece that does not rise from its base.
- `t_m` and `t_t` are the calipers of the moving piece and of the target.

The closed placement puts the base frame of the moving piece M relative to that of the
target T. `offset` and `turn` are applied afterwards, in T's base frame.

| Relation | Orientation of M | Origin of M in T's base frame | Opening direction | Default `travel` |
|---|---|---|---|---|
| `sits_on` | Turned 180° about T's x axis: the insides face each other. | `(0, 0, max(rim(T), rim(M)))` | +z of T | 1.25 × min(rim(T), rim(M)), at least 10 mm |
| `slides_into` | Same as T. | `(0, 0, (t_m + t_t) / 2)` | along the slide axis of T, positive direction | extent of M along the slide axis |
| `inside` | Same as T. | `(0, 0, (t_m + t_t) / 2)` | +z of T | 1.25 × rim(T), at least 10 mm |
| `laminated_onto` | Same as T. | `(0, 0, -(t_m + t_t) / 2)` for `face: outside`, `(0, 0, (t_m + t_t) / 2)` for `face: inside` | none | 0 |
| `next_to` | Same as T. | Beside T along +x, with `gap` between the bounding boxes of the two folded pieces, base planes level. | none | 0 |

- **`sits_on`.** The lid rests on the rim of the tray when the tray is the taller piece,
  and on the surface the tray stands on when the lid is deeper.
- **Slide axis.** With `along`, that axis of T's base frame. Without it: the one axis of
  T's base frame that no hinge of T's base panel crosses, so the open ends of a sleeve
  decide. If both axes qualify, or neither, `along` is required (E404).
- **`laminated_onto`.** The base panels coincide and M keeps its own folding, so a wrap
  follows the board it covers. `open` has no effect.
- The position at `open: k` is the closed placement moved by `k × travel` in the opening
  direction.

A Level 2 processor SHOULD report pieces that pass through each other in the closed
placement (W422), apart from `laminated_onto`.
