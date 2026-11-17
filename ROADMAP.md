# Roadmap

How ODL gets from this draft to a stable, public language. Each milestone has an exit
criterion; the next one starts when it is met.

## Where the draft stands

Done in 0.2 (draft):

- Specification chapters 0 to 13, a normative LALR(1) grammar without lookahead, a JSON
  Schema for the resolved dieline.
- Six complete examples and negative samples.
- A documentation site with outputs for AI agents (`llms.txt`, a spec card).
- An independent review of draft 0.1 by six reviewers, and its findings worked into 0.2.
- A check that parses every example and every code block of the documentation, in CI.

Not done: no processor exists. Nothing has been evaluated, so the semantics are untested
beyond the grammar. Draft 0.2 was audited once; the fixes from that audit have not been
audited again.

## Milestones

| # | Milestone | Content | Exit criterion |
|---|---|---|---|
| M1 | Review and freeze 0.2 | Review by structural designers and die makers. Write 20 designs across families: cases, folding cartons, crash-lock bottoms, trays, sleeves, mailers, displays, inserts. Close the open items marked "0.2" below. | All 20 designs are written without workarounds, or each workaround has an accepted proposal. |
| M2 | Reference processor (0.2) | Parser to syntax tree, evaluator, resolver to JSON and to the solved profile, SVG and DXF export, command line (`check`, `resolve`, `export`, `fmt`). Conformance suite: golden resolved JSON per example, one test per error code. | Every example resolves; a second, independent parser passes the conformance suite. |
| M3 | Folding (0.3) | Reference kinematics, Level 2 join verification, collision warning, `fit` placement. Straight hinges only; rendering and export of the folded model stay with the tools that read ODL. | The foldings of all M1 designs verify; a wrong seam or a wrong wall length is caught by a join. |
| M4 | Language growth (0.4) | A mirror operation, pieces at an angle, text in several languages and dimension annotations, print zones. Standard component library: tuck closures, crash-lock and auto bottoms, dust flaps, handles, hang tabs, tear strips. | The M1 designs shrink by at least a third in statements with no loss of meaning. |
| M5 | Solver level and edits (0.5) | Level 3: free values and relations (`mate`, `align`, `symmetric`, `clearance`). An edit format: change a parameter or attribute by name, get the list of entities that changed. | Tab-and-slot locks are written as relations; an edit never changes an entity it does not name or depend on. |
| M6 | Tooling and public release | Formatter, language server, syntax highlighting, importer from typed DXF to Level 0, web playground, documentation site. | A new user writes and folds a carton in the playground from the documentation alone. |
| 1.0 | Stability | Freeze syntax and semantics; versioning promise of `CONTRIBUTING.md` applies. | Two independent processors agree on the conformance suite. |

## Next: 0.3

Draft 0.3 makes ODL able to carry an existing library of parametric templates. Its
content is proposal 0001 (`proposals/0001-template-library-coverage.md`): mirror, fillets
in paths, outline fragments, strings in several languages, parameter roles, component
choice by option, folding defaults, lookup tables, dimension lines, piece count.

## Open items in the draft

| Item | Target | Note |
|---|---|---|
| Second audit of 0.2 | 0.2 | The first audit's fixes have not been audited again. |
| Confirm chapter 13 against ISO 19593-1 and the CFF2 and DDES specifications | 0.3 | Then make it normative. |
| Pieces at an angle to each other (dividers, partitions) | 0.3 | A fit relation for cross-halved pieces; piece count; pieces in loops. |
| Thickness-aware verification | 0.3 | Optional level above the reference model. |
| A mirror operation | 0.4 | Mirrored halves of an asymmetric blank are written twice. |
| Curved creases made of several segments | 0.4 | A curved hinge is one arc or one Bézier segment. |
| Laminated constructions (wrap on greyboard) | 0.4 | `laminated_onto` places the wrap; turn-ins and wrapped edges need constructs. |
| Kinds for foil, braille and drilling | 0.4 | Custom kinds today. |
| Titles and labels in several languages | 0.4 | One string each. |
| Canonical formatting of source programs | 0.4 | With the formatter. |
| Solver-aided relations | 0.5 | Words reserved in chapter 8.4. |

## Decisions

| Decision | Status |
|---|---|
| Name | Decided: ODL, "Open Dieline Language", files `.odl`. |
| License | Decided: Apache-2.0 for specification, grammar, schema and tools. |
| Copyright holder | Decided: PROVOTIVE CO., LTD. |
| Sheet layout | Decided: outside the language; each CAD system handles it. |
| 3D presentation | Decided: outside the language. ODL states fold intent (hinge, angle, step, join); it defines no folded shape for curved creases, no thickness model and no rendering. |
| Governance | Open. Proposed: company-owned until 1.0, proposals in the open. |
| Home | Open. Repository name, organisation, and a domain for the schema `$id` and the site; the schema uses a URN until then. Decide at M6. |
