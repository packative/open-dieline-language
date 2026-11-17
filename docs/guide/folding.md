---
description: "How to describe folding in ODL: steps and angles, the sign convention, joins for glue, tuck and lock, several foldings per design, fitting pieces, and what is left to tools."
---

# Folding

A folding says how the flat blank becomes the package. It is optional: a design without
one is a complete dieline. A design may have several, for example the erected pack and
the glued blank folded flat for shipping.

## Steps and Angles

```odl
folding erect "Erect and close" {
  base: front
  step "Form the tube" {
    fold right, back, left, glue_flap to 90deg
  }
  step "Close the bottom" {
    duration: 1.5s
    fold bottom to 90deg
  }
}
```

- `base` is the panel that stays still.
- Steps run in order. Every hinge starts flat at `0deg` and keeps its angle until a
  later step changes it.
- `fold` names hinges and the angle they reach. A hinge made by attaching a panel has
  that panel's name. A list name folds every item.

## The Sign of an Angle

| Angle | Meaning |
|---|---|
| `0deg` | Flat |
| `90deg` | A box corner: the insides of the two panels turn toward each other |
| `180deg` | Folded flat, insides together |
| negative | Folded the other way, outsides toward each other |

The sign does not depend on which face is drawn, which panel is the base or how the
hinge was drawn.

## Joins

A join states that two faces lie against each other after a step.

```odl
join glue seam: glue_flap.outside to left.inside { adhesive: "hot melt" }
join tuck top_lock: tuck.outside to front.inside
```

| Type | Meaning |
|---|---|
| `glue` | Bonded with adhesive |
| `tuck` | A flap pushed in behind a panel |
| `lock` | A tab held in a slot or behind an edge |
| `contact` | Touching without holding |

Write a join after the step that brings the faces together. It holds from then on. The
two faces say which panel lies on which side of the other.

A processor at Level 2 verifies each join from the geometry: the panels are parallel,
the named faces look at each other, and they overlap within a tolerance.

!!! warning "Limits of join checking in draft 0.1"
    The reference model has no board thickness, so a join cannot tell an inside lap from
    an outside lap, and it does not prove that a tube closes edge to edge. See
    [Known Issues](../project/known-issues.md).

## Several Foldings

```odl
folding shipped "Glued and folded flat" {
  base: front
  step "Fold the glue flap over" {
    fold glue_flap to 180deg
  }
  step "Fold the back over and glue" {
    fold back to 180deg
  }
  join glue seam: glue_flap.outside to left.inside
}
```

## Fitting Pieces

```odl
fit lid sits_on tray { open: 0 }
```

| Relation | Meaning |
|---|---|
| `sits_on` | Placed over the target; comes off by lifting |
| `slides_into` | Slides into the target, like a drawer |
| `inside` | Lies in the target |
| `laminated_onto` | Glued flat onto the target |
| `next_to` | Shown side by side |

The exact placement of each relation is defined in chapter [9.7](../spec/09-folding.md).

## Curved Creases

A hinge may be one arc or one Bézier segment. ODL records the crease and the fold angle
you intend. It defines no folded shape for it: board bends along a curved crease, and
how that shape is computed or shown is left to the tool.

## What ODL Does Not Define

ODL states which hinge folds, by what angle and in what order. Meshes, board thickness
in 3D, animation and rendering belong to the tool that reads the program.
