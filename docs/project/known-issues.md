---
description: "The limits of ODL 0.6 and its reference processor: what the processor does not evaluate, verification without board thickness, informative exchange mappings, and what the drafts 0.2 and 0.3 changed."
---

# Known Issues

Still Open lists the limits of version 0.6. The reference processor in this repository
(`validator/`) implements 0.6 and resolves all eleven examples to the schema of chapter
11. ODL Studio draws its result. The diagnostics the processor reports for what it does
not evaluate are listed there too.

Draft 0.1 was reviewed by six independent reviewers: a die maker, a language-spec
auditor, a geometry validator, an AI-agent reviewer, an exchange-format reviewer and a
CAD-product reviewer. Draft 0.2 is the response; drafts 0.3 to 0.5 followed. The two
tables below record what drafts 0.2 and 0.3 changed. The [Changelog](changelog.md)
records every version.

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

## Added in 0.3

Draft 0.3 makes ODL able to carry an existing library of parametric templates. A survey
of 523 templates showed what such a library uses that 0.2 could not say.

| Need | Templates in the survey | Construct |
|---|---|---|
| Mirrored parts | 130 | `group`, `mirror`, `mirrored` |
| Rounded corners where two lines meet | 145 | `fillet`, `chamfer` in a path |
| Shared runs of outline | 123 | `follow` in a path; components that export a path |
| Labels in several languages | 523 | `"text" [ko: "...", ja: "..."]` |
| Main dimensions, grouped and hidden options | 466 | `role`, `group`, `show_when`, `output` |
| A part chosen by an option | 56 | a conditional call in `use`; `component.defaults` |
| Perforation lengths set once | 46 | `perf_cut`, `perf_tie` in `process` |
| A fold angle per line kind | 157 | `defaults`, `fold all to defaults`, `panel_at`, `hinge_at` |
| Values by board grade | 25 | `table` |
| Dimension lines, grain marks | 51 | `dimension`, `grain_mark`, `grain_axis` |
| Identical pieces, interlocking dividers | 4 | `count`, fit relation `crosses` |

## Still Open

| Limit | Effect |
|---|---|
| One implementation | The rules have been exercised by one processor written from the specification, and by the reference processor in `validator/`. A second, independent implementation by another team has not confirmed them |
| `free` and `relate` | The reference processor does not solve constraints; it reports E264 |
| Designs used as components | The reference processor imports components, not designs of imported files (7.5); it reports E240. No other processor implements them either |
| Mirrored edge components | The reference processor does not place a mirrored component on an edge; it reports E240 |
| Allowances on curves | The reference processor does not add a wrap allowance on a curved hinge or across a curved edge; it reports E240 |
| Words and strings in the JSON form | Both are JSON strings; a writer of the solved profile tells them apart by the key |
| A wrap covers one piece | A case with several boards under one sheet (front, spine, back, with gaps) is still drawn by hand and placed with `laminated_onto` |
| Free values and relations are untested | Level 3 (8.4) is specified; no processor has implemented it, so its rules have not been exercised |
| Verification has no board thickness | An error smaller than the tolerance, about one caliper, passes. Which glued panel is inside is recorded, not measured |
| Curved creases have no folded shape | Joins behind a curved crease are not verified |
| Chapter 13 is informative | The mappings to PDF processing steps and CFF2 were compiled from public descriptions and are not confirmed against the standards |
| No sheet layout, no 3D rendering | Out of scope by decision |
| No canonical formatting of source programs | Only the solved profile has a canonical form |

## Figures

The figures on this site are drawn by an ODL processor from the example programs.
