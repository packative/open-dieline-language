# Changelog

## 0.1 (draft, unreleased)

First draft of the language.

- Block syntax with parameters, units, expressions and derived values.
- Panels attached edge to edge, hinges, splits, shape functions and paths.
- Line kinds with arguments: `cut`, `crease`, `perf`, `perf_crease`, `half_cut`; nicks;
  annotation kinds.
- Materials, process block, requirements and checks.
- Components with exported entities; loops and conditions.
- Foldings: steps, signed angles, joins, multi-piece fits; reference kinematics.
- Resolved dieline (JSON Schema) and the solved profile.
- Curved hinges (one arc or Bézier segment); their fold angle is recorded, their folded
  shape is outside the language.
- Loops over lists of panels, with entity-indexed names (`top[front]`).
- Placement rules for every `fit` relation; layout rule for dashed line kinds.
- Normative Lark grammar, five examples, negative samples and a grammar check.
- Documentation site (MkDocs, Packative brand theme) published with GitHub Pages:
  tutorial, concepts, cookbook, folding guide, example pages with flat layouts,
  reference, known issues, FAQ.
- For AI agents: `llms.txt`, `llms-full.txt`, a Markdown copy of every page, a spec card
  sized for a prompt, and `AGENTS.md`.
