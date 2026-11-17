# Roadmap

How PDL gets from this draft to a stable, public language. Each milestone has an exit
criterion; the next one starts when it is met.

## Where the draft stands

Done in 0.1 (draft):

- Specification chapters 0 to 12, a normative LALR(1) grammar, a JSON Schema for the
  resolved dieline.
- Four complete examples (shipping case, tuck-end carton with a component, two-piece tray
  and lid, solved profile) and negative samples.
- A check that parses every example and every code block of the specification, in CI.

Not done: no processor exists. Nothing has been evaluated, so the semantics are untested
beyond the grammar.

## Milestones

| # | Milestone | Content | Exit criterion |
|---|---|---|---|
| M1 | Review and freeze 0.1 | Review by structural designers and die makers. Write 20 designs across families: cases, folding cartons, crash-lock bottoms, trays, sleeves, mailers, displays, inserts. Close the open items marked "0.1" below. | All 20 designs are written without workarounds, or each workaround has an accepted proposal. |
| M2 | Reference processor (0.2) | Parser to syntax tree, evaluator, resolver to JSON and to the solved profile, SVG and DXF export, command line (`check`, `resolve`, `export`, `fmt`). Conformance suite: golden resolved JSON per example, one test per error code. | Every example resolves; a second, independent parser passes the conformance suite. |
| M3 | Folding (0.3) | Reference kinematics, Level 2 join verification, collision warning, placement rules for every `fit` relation, export of the folded model with one animation per folding. | The foldings of all M1 designs verify; a wrong seam or a wrong wall length is caught by a join. |
| M4 | Language growth (0.4) | Edge features (notch, tab and slot locks), mirror and repeat operations, curved creases, text and dimension annotations, print zones. Standard component library: tuck closures, crash-lock and auto bottoms, dust flaps, handles, hang tabs, tear strips. | The M1 designs shrink by at least a third in statements with no loss of meaning. |
| M5 | Solver level and edits (0.5) | Level 3: free values and relations (`mate`, `align`, `symmetric`, `clearance`). An edit format: change a parameter or attribute by name, get the list of entities that changed. | Tab-and-slot locks are written as relations; an edit never changes an entity it does not name or depend on. |
| M6 | Tooling and public release | Formatter, language server, syntax highlighting, importer from typed DXF to Level 0, web playground, documentation site. | A new user writes and folds a carton in the playground from the documentation alone. |
| 1.0 | Stability | Freeze syntax and semantics; versioning promise of `CONTRIBUTING.md` applies. | Two independent processors agree on the conformance suite. |

## Open items in the draft

| Item | Target | Note |
|---|---|---|
| Placement rules for each `fit` relation | 0.1 | Chapter 9.7 states the intent only. |
| Phase of dashed kinds at corners and junctions | 0.1 | Chapter 6.1 fixes centring; meeting lines need a rule. |
| Repetition without loops over names | 0.1 | Eight flaps of a case are eight statements. Options: lists of panels in `for`, or a `mirror` statement. |
| Titles and labels in several languages | 0.1 | Today one string each. |
| Whether thickness-aware folding becomes normative | 0.3 | Chapter 9.4 keeps it a presentation. |
| Curved creases | 0.4 | A hinge is straight in 0.1. |
| Laminated constructions (wrap on greyboard) | 0.4 | `laminated_onto` exists as a fit; turn-ins and wrapped edges need constructs. |
| Material compensation functions | 0.4 | Today plain expressions over `caliper`. A library of named allowances would make them comparable across designs. |
| Solver-aided relations | 0.5 | Words reserved in chapter 8.4. |

## Decisions before a public release

| Decision | Options | Proposed |
|---|---|---|
| Name | Keep "PDL". The acronym is also used for page description languages and other languages. | Keep PDL, always written out as "Parametric Dieline Language" on first use; check trademarks before launch. |
| License | Apache-2.0 for everything; or Apache-2.0 for code and CC BY 4.0 for the specification text. | Apache-2.0 for everything (patent grant, one license to explain). |
| Copyright holder and governance | Company-owned with outside contributions under a contributor agreement; or a neutral home later. | Company-owned until 1.0, proposals in the open. |
| Home | Repository name, organisation, domain for the schema `$id` and the site. | Decide at M6; the schema uses a URN until then. |
