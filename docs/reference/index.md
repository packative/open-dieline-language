---
description: "Entry point to the normative material: the specification chapters, the grammar and the JSON Schema of the resolved dieline."
---

# Reference

The reference is the normative part of this documentation. The guides explain; the
reference decides.

| Document | What it defines |
|---|---|
| [Specification](../spec/00-overview.md) | The meaning of every construct, in chapters 0 to 13 |
| [Grammar](grammar.md) | The syntax, as an LALR grammar. Normative for what parses |
| [Python Package](syntax-checker.md) | The package `open-dieline-language` (import name `odl_lang`): the syntax checker, and the reference processor that resolves a design and writes DXF |
| [ODL Studio](studio.md) | An editor with a preview of the resolved dieline |
| [Resolved Dieline Schema](schema.md) | The JSON form of an evaluated design |
| [Diagnostics](../spec/12-diagnostics.md) | Every error and warning code |

## Chapters

| # | Chapter | Covers |
|---|---|---|
| 0 | [Overview](../spec/00-overview.md) | Goals, scope, conformance levels, terms |
| 1 | [Lexical Structure](../spec/01-lexical-structure.md) | Names, numbers and units, reserved words, version line |
| 2 | [Program Structure](../spec/02-program-structure.md) | Files, designs, pieces, scopes |
| 3 | [Types and Expressions](../spec/03-types-and-expressions.md) | Types, parameters, operators, functions |
| 4 | [Materials](../spec/04-materials.md) | Board class, caliper, grain |
| 5 | [Panels and Geometry](../spec/05-panels-and-geometry.md) | Frames, panels, shapes, paths, hinges, selectors |
| 6 | [Line Kinds](../spec/06-line-kinds.md) | Cut, crease, perforation, cut-crease, half cut, nicks |
| 7 | [Linework and Components](../spec/07-linework-and-components.md) | `draw`, loops, conditions, components |
| 8 | [Requirements and Checks](../spec/08-requirements-and-checks.md) | `require`, `check`, built-in rules |
| 9 | [Folding](../spec/09-folding.md) | Steps, angles, joins, fits |
| 10 | [Process](../spec/10-process.md) | Manufacturing defaults and limits |
| 11 | [Resolved Dieline](../spec/11-resolved-dieline.md) | Evaluation, JSON form, solved profile |
| 12 | [Diagnostics](../spec/12-diagnostics.md) | Error and warning codes |
| 13 | [Exchange Mappings](../spec/13-exchange-mappings.md) | Informative: PDF processing steps, CFF2, DXF |

Version 0.6 is in development. See [Known Issues](../project/known-issues.md) before relying on a rule.
