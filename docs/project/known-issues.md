---
description: "What draft 0.2 fixed from the review of draft 0.1, and the limits that remain: no processor, verification without board thickness, structures that cannot be written, informative exchange mappings."
---

# Known Issues

Draft 0.1 was reviewed by six independent reviewers: a die maker, a language-spec
auditor, a geometry validator, an AI-agent reviewer, an exchange-format reviewer and a
CAD-product reviewer. Draft 0.2 is the response. This page says what changed and what
is still open.

!!! warning "How far draft 0.2 has been checked"
    Draft 0.2 was audited once after it was written, by an independent reviewer who
    probed the grammar and recomputed the examples by hand. The audit found two blocking
    and nine major defects; they are fixed in this text. The fixes themselves have not
    been audited again, and no processor has evaluated any of it.

## Fixed in 0.2

| Finding | Change |
|---|---|
| `along`, `kind`, `piece` could not be used as attribute key or member | Reserved words are allowed after `.`, as attribute keys and as argument names |
| `split` could not be used in a loop; `use` required `on` | `split ... into` takes indexed names; components can be placed `at` a point or on nothing |
| `width` and `height` of an attached panel ran along its hinge | They are the panel's extent on the blank. `depth` is the extent away from the hinge |
| Coordinates inside an attached panel needed the hinge frame | `draw ... in <panel>` uses x right, y up, from the lower-left corner of an attached panel. Only a `path` outline of an attached panel uses the hinge frame |
| Pairs in `extend` depended on the edge | A pair is (left, right) or (bottom, top) on every edge |
| One namespace caused clashes | Entities, hinges and words (roles, kinds, join types, enum values) are separate |
| Cuts were applied after the body was evaluated | A cut takes effect where its statement stands |
| Two rules for comparing lengths | One rule, with the drawing tolerance |
| `min_gap(cut, crease)` was always 0 | Lines that touch are ignored |
| The grammar accepted malformed paths and bad string escapes | A path has exactly one `move`, first; only the two defined escapes parse |
| The grammar used lookahead and terminal priorities | Removed, so the grammar can drive constrained decoding |
| The solved profile could not express every program | Hinges have their own namespace; declarations may carry qualified names; a hinge can state its own path |
| Crease side and fold direction contradicted trade practice | `side` is the face the tool enters; a hinge folds away from it |
| A join proved little | Three forms: face to face, edge to edge (a tube closes), tab through slot. Each has stated verification rules |
| Several tabs on one edge could not be written | `on <edge> from a to b` |
| Fit placement mixed thickness models and had a left-handed frame | No thickness terms; a right-handed base frame; the mirroring of `sits_on` is stated |
| `extend` had no formula | The outline is given vertex by vertex |
| Few tooling kinds, no escape for unknown ones | `score`, `kiss_cut`, `emboss`; rule thickness, tool id and bridges per line; custom `x_` kinds; extension attributes |
| No text | `text` statement |
| No board allowance data | `inside_loss`, `outside_gain`, `ref` on a material |
| No exchange mappings | Chapter 13, informative |
| Errors in the examples | Tear line round three walls, lid with glued corners, corrected checks |

## Still Open

| Limit | Effect |
|---|---|
| No reference processor | Programs can be parsed, not evaluated. Every rule on this site is unexercised |
| Verification has no board thickness | An error smaller than the tolerance, about one caliper, passes. Which glued panel is inside is recorded, not measured |
| Curved creases have no folded shape | Joins behind a curved crease are not verified |
| Pieces at an angle to each other | Interlocking dividers and cross-halved partitions cannot be assembled: every fit keeps the moving piece parallel to the target |
| No piece count, no pieces in loops | A set of identical dividers is written out one by one |
| No mirror operation | Mirrored halves of an asymmetric blank are written twice |
| Chapter 13 is informative | The mappings to PDF processing steps and CFF2 were compiled from public descriptions and are not confirmed against the standards |
| No foil, braille or drilling kinds | Carried as custom kinds |
| No dimension lines | Tools draw dimensions themselves |
| No sheet layout, no 3D rendering | Out of scope by decision |
| No canonical formatting of source programs | Only the solved profile has a canonical form |
| Labels and titles in one language | One string each |

## Figures

The figures on this site are illustrations drawn by hand from the rules, not the output
of a processor.
