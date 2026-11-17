# Roadmap

How ODL gets from this draft to a stable, public language. Each milestone has an exit
criterion; the next one starts when it is met.

## Where the draft stands

Done in 0.3 (draft):

- Specification chapters 0 to 13, a normative LALR grammar without lookahead, a JSON
  Schema for the resolved dieline.
- Seven complete examples and negative samples.
- A documentation site with outputs for AI agents (`llms.txt`, a spec card).
- Draft 0.1 reviewed by six reviewers; draft 0.2 written in response and audited once.
- Draft 0.3: the constructs an existing template library needs, from a survey of 523
  templates (proposal 0001).
- A check that parses every example and every code block of the documentation, in CI.

- A reference processor (`processor/`): Level 0, Level 1 and most of Level 2, with
  102 tests. It evaluates and draws all seven examples and writes the solved profile.

Not done: `split`, `import`, counted pieces, slot joins, fit placement, perforation
expansion, DXF export, a formatter. One implementation only.

## Milestones

| # | Milestone | Content | Exit criterion |
|---|---|---|---|
| M1 | Review and freeze 0.3 | Review by structural designers and die makers. Write 20 designs across families: cases, folding cartons, crash-lock bottoms, trays, sleeves, mailers, displays, inserts. Close the open items marked "0.3" below. | All 20 designs are written without workarounds, or each workaround has an accepted proposal. |
| M2 | Reference processor (0.2) | Parser to syntax tree, evaluator, resolver to JSON and to the solved profile, SVG and DXF export, command line (`check`, `resolve`, `export`, `fmt`). Conformance suite: golden resolved JSON per example, one test per error code. | Every example resolves; a second, independent parser passes the conformance suite. |
| M3 | Folding (0.3) | Reference kinematics, Level 2 join verification, collision warning, `fit` placement. Straight hinges only; rendering and export of the folded model stay with the tools that read ODL. | The foldings of all M1 designs verify; a wrong seam or a wrong wall length is caught by a join. |
| M4 | Language growth (0.4) | Kinds for foil, braille and drilling; laminated constructions and dimension annotations, print zones. Standard component library: tuck closures, crash-lock and auto bottoms, dust flaps, handles, hang tabs, tear strips. | The M1 designs shrink by at least a third in statements with no loss of meaning. |
| M5 | Solver level and edits (0.5) | Level 3: free values and relations (`mate`, `align`, `symmetric`, `clearance`). An edit format: change a parameter or attribute by name, get the list of entities that changed. | Tab-and-slot locks are written as relations; an edit never changes an entity it does not name or depend on. |
| M6 | Tooling and public release | Formatter, language server, syntax highlighting, importer from typed DXF to Level 0, web playground, documentation site. | A new user writes and folds a carton in the playground from the documentation alone. |
| 1.0 | Stability | Freeze syntax and semantics; versioning promise of `CONTRIBUTING.md` applies. | Two independent processors agree on the conformance suite. |

## Open items in the draft

| Item | Target | Note |
|---|---|---|
| Finish the reference processor | 0.3 | `split`, `import`, counted pieces, slot joins, fit placement, perforation expansion. |
| Migration tooling | 0.4 | Convert drawings of loose lines to the solved profile, and lift them to parametric programs; an equivalence test per template. |
| Confirm chapter 13 against ISO 19593-1 and the CFF2 and DDES specifications | 0.3 | Then make it normative. |
| Thickness-aware verification | 0.3 | Optional level above the reference model. |
| Curved creases made of several segments | 0.4 | A curved hinge is one arc or one Bézier segment. |
| Laminated constructions (wrap on greyboard) | 0.4 | `laminated_onto` places the wrap; turn-ins and wrapped edges need constructs. |
| Kinds for foil, braille and drilling | 0.4 | Custom kinds today. |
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
