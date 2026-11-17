---
description: "The confirmed defects and limits of ODL draft 0.1 found in review, grouped by area, with what each one means for a program written today."
---

# Known Issues

Draft 0.1 was reviewed by six independent reviewers: a die maker, a language-spec
auditor, a geometry validator, an AI-agent reviewer, an exchange-format reviewer and a
CAD-product reviewer. This page lists what they confirmed. Nothing here is fixed yet;
the fixes are the content of draft 0.2.

## Language and Grammar

| Issue | Effect today |
|---|---|
| `along`, `kind` and `piece` are reserved words, but the specification uses them as an attribute key and as members (`fit ... { along: x }`, `h.kind`, `p.piece`) | These forms do not parse |
| `split ... into` takes plain names only | `split` cannot be used in a loop |
| `use` requires `on` | A component cannot be placed without an edge |
| `width` and `height` of an attached panel run along and away from its hinge | They are not the panel's size across the blank; compare edge lengths instead |
| One namespace for parameters, panels, roles and enum values, with no stated lookup order | A parameter and a panel cannot share a name; an enum value can clash with a declared name |
| Closed cuts are applied after the body is evaluated, while the body reads edges and areas | A value can differ between a `let` and a `check` |
| The grammar accepts forms the specification forbids (two `move`s in a path, use before declaration, any expression as a fold target) | Parsing does not prove a program valid |
| The solved profile cannot express every program: hinge names collide with panel names, and mangled names can collide with user names | Round trip through the solved profile is not guaranteed |

## Geometry and Folding

| Issue | Effect today |
|---|---|
| The reference folding model has no board thickness | A join cannot tell an inside lap from an outside lap, and a wall that is one caliper too long still passes |
| A join checks the direction normal to the seam only | It does not prove that a tube closes edge to edge |
| `min_gap(cut, crease)` has no exclusion for lines that meet | It is 0 for every real blank, so the check always fails |
| The default crease `side` and the stated fold direction contradict trade practice | Do not rely on `crease(side: ...)` or warning W420 |
| `sits_on` mixes thickness models and mirrors the moving piece | Placement of an asymmetric lid is ambiguous |
| `extend` has no formula for how `inset`, `taper` and `round` combine | Two processors may draw different outer corners |

## What Cannot Be Written

| Structure | Missing construct |
|---|---|
| Several tabs or flaps on one edge | Partial-edge attachment |
| Tab-in-slot locks | A join between a tab and a slot, with clearance |
| Interlocking dividers, perpendicular pieces | A cross fit relation; pieces in loops |
| A mirrored half of an asymmetric blank | A mirror operation |
| Emboss, kiss cut, scoring distinct from creasing, zipper geometry | More tooling kinds |
| Rule thickness per line, bridges | Per-line tooling data |
| Text and dimensions | Annotation statements |

## Exchange with Other Systems

There are no normative mappings yet to CFF2, DDES, DXF layers or PDF processing-step
layers, and no reference importer or exporter. See the [Roadmap](roadmap.md).

## Examples

- The lid of the tray-and-lid example has no glued corners.
- In the tuck-end carton the tear line runs across the front only; a real tear-open
  feature continues through the side walls.
- The figures on this site are illustrations drawn by hand from the rules, not the
  output of a processor.
