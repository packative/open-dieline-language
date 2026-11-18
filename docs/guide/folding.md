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

A join states that two things meet after a step. There are three forms.

```odl
join glue seam: glue_flap.outside to left.inside { adhesive: "hot melt" }
join contact corner: left.right to front.left
join lock catch: tab through slot_line { clearance: 1mm }
```

| Form | States |
|---|---|
| Face to face | Two faces lie against each other; the faces also say which panel is on which side |
| Edge to edge | Two edges lie along each other: a tube or a corner closes |
| Panel through slot | A tab passes through a cut |

| Type | Meaning |
|---|---|
| `glue` | Bonded with adhesive |
| `tuck` | A flap pushed in behind a panel |
| `lock` | A tab held in a slot or behind an edge |
| `contact` | Touching without holding |

Write a join after the step that brings the parts together. It holds from then on.

A processor at Level 2 verifies each join from the geometry. A wall that is too long, a
glue flap on the wrong panel or a tab that misses its slot fails a join instead of
producing a plausible picture.

!!! warning "What verification does not prove"
    The reference model has no board thickness. It verifies sizes, angles and joins to
    within a tolerance of about one caliper, and it records, without measuring, which of
    two glued panels is on the inside. Thickness-exact fit is left to tools.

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
| `laminated_onto` | Glued flat onto the target. A piece declared with `wrap` needs no `fit` |
| `next_to` | Shown side by side |

The exact placement of each relation is defined in chapter [9.7](../spec/09-folding.md).

## Curved Creases

A hinge may be one arc, one Bézier segment, or a chain of tangent segments declared
with `hinge ... along`. ODL records the crease and the fold angle
you intend. It defines no folded shape for it: board bends along a curved crease, and
how that shape is computed or shown is left to the tool.

## What ODL Does Not Define

ODL states which hinge folds, by what angle and in what order. Meshes, board thickness
in 3D, animation and rendering belong to the tool that reads the program.
