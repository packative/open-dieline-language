# Proposal 0003: Curved hinges of several segments (target: 0.4)

Status: accepted into draft 0.4. Where this text differs from the specification, the
specification holds. The open questions were settled as proposed: tangency within 1°,
and straight segments anywhere in a chain.

## Motivation

A curved hinge is one circular arc or one cubic Bézier segment (5.6, E307). Real curved
creases are often drawn as a chain: two arcs of different radius, or an arc that runs
into a short straight end. Pillow packs, curved-edge trays and petal closures use them.
Today such a crease must be approximated by one arc, which moves the line, or drawn as
linework, which loses the hinge.

## Proposed change

A curved hinge MAY be a chain of segments: arcs, cubic Bézier segments and straight
segments, in any order.

Rules:

- Consecutive segments are tangent at their joint, within 1° (E307 otherwise). A chain
  with a corner is two hinges.
- The chain does not cross itself, and its curvature does not change sign: every curved
  segment bends to the same side. Straight segments are allowed anywhere in the chain.
- A chain of straight segments only stays what it is today: collinear runs of a
  straight hinge.
- The chord of the hinge is the line from the start of the first segment to the end of
  the last. The hinge frame of an attached panel (5.5) uses this chord.
- `.curved` is true when any segment is curved. `.length` is the sum of the segment
  lengths. `@` positions run along the chain.
- A fold angle on such a hinge stays a statement of intent (9.4). Nothing changes in the
  reference model: the panel behind the hinge has no position.

No syntax changes. `along <path>` and a `path` outline already accept several segments;
only the rule that rejects them is relaxed. In the resolved dieline a hinge already has
a list of `segments`.

## Example: before and after

Today, in ODL 0.3:

```odl
odl 0.3

design curved_front "Tray wall on a curved crease" {
  param W: length = 120mm
  param D: length = 80mm
  param H: length = 30mm

  # The wanted crease is flat in the middle and tighter at the ends.
  # 0.3 allows one arc only, so the crease is moved to a single arc of the same depth.
  panel base = path {
    move (0mm, 0mm)
    arc to (W, 0mm) bulge -0.2 as front_edge
    line to (W, D)
    line to (0mm, D)
    close
  }
  panel front: wall = path {
    move (W, 0mm)
    line to (W, H)
    line to (0mm, H)
    line to (0mm, 0mm)
  } on base.front_edge
}
```

With this proposal:

```text
odl 0.4

design curved_front "Tray wall on a curved crease" {
  param W: length = 120mm
  param D: length = 80mm
  param H: length = 30mm

  # the same crease as drawn: a tight arc, a flat arc, a tight arc, tangent at the joints
  let crease = path {
    move (0mm, 0mm)
    arc to (23mm, -9.3mm) radius 45mm ccw       # turns 32deg
    arc to (W - 23mm, -9.3mm) radius 354mm ccw  # turns 12deg; tangent to both end arcs at W = 120mm
    arc to (W, 0mm) radius 45mm ccw
  }
  panel base = path {
    move (0mm, 0mm)
    follow crease
    line to (W, D)
    line to (0mm, D)
    close
  }
  panel front: wall = path {
    move (W, 0mm)
    follow crease reversed
    line to (0mm, -H)
    line to (W, -H)
    close
  }
  hinge front_fold: base ~ front along crease as crease
}
```

The three arcs are one hinge, `front_fold`, with one fold angle. In 0.3 the last line is E307.

## Not proposed

- A curved hinge with an inflection (an S-shaped crease). Board does not fold along it
  as one line.
- A folded shape for curved creases. That stays outside the language.

## Compatibility

Every 0.3 program keeps its meaning. Programs that E307 rejected for "more than one
segment" become valid when they meet the rules above.

## Open questions

1. Should the tangency limit be 1° or the drawing tolerance expressed as a distance?
2. Should a straight segment in the middle of the chain be allowed, or only at its ends?
