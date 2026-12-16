---
description: "What ODL is, its goals and scope, conformance levels 0 to 3, and the terms used across the specification."
---

# 0. Overview

Status: **0.6**, in development. Until 1.0, a minor version may change any part of the language;
the version line of a program (2.1) says which version it was written for.

## 0.1 What ODL is

ODL, the Open Dieline Language, is a text language for packaging dielines. An ODL
program describes a package as a set of named panels joined by fold lines, the tooling
lines that are cut, creased, perforated or half-cut into the board, the material it is
made of, and, optionally, how the flat blank folds into its three-dimensional shape.

An ODL program is not a drawing. It is the recipe a drawing is computed from: change a
parameter and every dependent panel, flap and cut-out follows. A conforming processor
turns a program into a **resolved dieline**: exact geometry in millimetres, with every
line typed by its manufacturing operation and every fold carrying its angle and step.

## 0.2 Goals

1. **One source for 2D and 3D.** The same program yields the flat die drawing and the
   folded shape. Folding is declared on named panels, not on coordinates.
2. **Manufacturing semantics first.** Every line has a kind (cut, crease, perforation,
   cut-crease, half cut, ...). Board, grain direction and process are part of the program.
3. **Names, not coordinates.** Panels, hinges and features have stable names. Nothing
   refers to "edge 17". An edit to a parameter never changes what a name means.
4. **Deterministic and total.** Evaluating a program always terminates and always gives
   the same result. There is no recursion, no unbounded loop and no hidden state.
5. **Readable and writable by people and by models.** A small keyword grammar, LALR(1),
   insensitive to line breaks, that can be used to constrain a text generator token by
   token. Design intent is stated once; dependent numbers are computed, not typed.
6. **Verifiable.** Requirements and checks are part of the program, and a processor
   reports exactly which one failed and where.
7. **Round-trippable.** The resolved dieline is itself valid ODL (the *solved profile*),
   so any drawing, imported or computed, has an ODL form.

## 0.3 Scope and non-goals

ODL is a language definition: what a program may say and what it means. It is meant to
be read and written by CAD systems and other tools. How a tool draws, renders, lays out
or manufactures what a program describes is that tool's business.

Outside the language:

- **Sheet layout.** Placing blanks on a sheet, step and repeat, nesting, die-board and
  stripping tools. ODL describes one design; each CAD system handles layout itself.
- **3D presentation.** ODL states which hinge folds, by what angle and in what order
  (chapter 9). It does not define meshes, board thickness in 3D, the bent shape of board
  at a curved crease, animation or rendering.
- **Artwork, print and finishing.** ODL carries no graphics and no print areas: bleed,
  safety margins, varnish, foil, embossing, braille, drilling and registration marks are derived from the cut outline
  by the system that prepares the print.
- **Board catalogues.** A program states the board values its geometry depends on; which
  board is used, and its trade data, comes from the system that evaluates it (4.5).
- **Physical simulation.** Whether the board cracks or the glue holds is for tools that
  consume ODL.
- **A general-purpose programming language.** There are no user functions, no I/O, no
  strings to compute with.

## 0.4 Conformance levels

A program states nothing about its level; the level is a property of the constructs it
uses. A processor states the highest level it supports.

| Level | Name | Constructs |
|---|---|---|
| 0 | Solved | `design`, `meta`, `drawing`, `material`, `process`, `piece`, `panel` with literal `path` outlines, `hinge`, `draw`, `text` and `dimension` with literal geometry, `nick`, `folding`. Numeric literals only. |
| 1 | Parametric | Level 0 plus `param`, `output`, `let`, `table`, expressions, attached panels (`on`), shape functions, fillets and `follow` in paths, `split`, `merge`, `group` / `mirror`, `for`, `if`, `component` / `use`, `require`, `check`. |
| 2 | Folding-verified | Level 1 plus verification of `join` and `fit` statements against the folded shape (chapter 9.6). |
| 3 | Solver-aided | Level 2 plus `free` values and `relate`: values the processor solves for so that stated relations hold (chapter 8.4). |

Levels 0 and 1 share one grammar. Level 0 is the subset a resolver writes and an importer
of plain drawings reads.

## 0.5 Terms

| Term | Meaning |
|---|---|
| Blank | The flat, die-cut piece of board before folding. |
| Piece | One blank of a design. A design has one or more pieces (a tray and its lid). |
| Panel | A flat region of a piece bounded by its outline; it stays rigid when the piece folds. |
| Hinge | A fold line shared by exactly two panels. |
| Word | A name with a fixed meaning in its position: a role, a line kind, a join type, a fit relation, an enumerated value. Words are not declared. |
| Line kind | The manufacturing operation of a line: cut, crease, perforation, ... (chapter 6). |
| Inside / outside | The two faces of the board. The inside is the face toward the packed product. |
| Caliper | Board thickness. |
| Grain | The machine direction of paperboard or the flute direction of corrugated board. |
| Processor | Any tool that reads ODL: a parser, checker, resolver, exporter or viewer. |
| Resolved dieline | The result of evaluating a program (chapter 11). |

## 0.6 Notation

The words MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119. The normative grammar
is [`grammar/odl.lark`](../reference/grammar.md); grammar excerpts in the chapters are
informative copies. Complete programs are in the [examples](../examples/index.md).

## 0.7 Chapters

| # | Chapter |
|---|---|
| 1 | [Lexical structure](01-lexical-structure.md) |
| 2 | [Program structure](02-program-structure.md) |
| 3 | [Types, parameters and expressions](03-types-and-expressions.md) |
| 4 | [Materials](04-materials.md) |
| 5 | [Panels and geometry](05-panels-and-geometry.md) |
| 6 | [Line kinds](06-line-kinds.md) |
| 7 | [Linework, components and control flow](07-linework-and-components.md) |
| 8 | [Requirements and checks](08-requirements-and-checks.md) |
| 9 | [Folding](09-folding.md) |
| 10 | [Process](10-process.md) |
| 11 | [Evaluation and the resolved dieline](11-resolved-dieline.md) |
| 12 | [Diagnostics](12-diagnostics.md) |
| 13 | [Exchange mappings](13-exchange-mappings.md) (informative) |
