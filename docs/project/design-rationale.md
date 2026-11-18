---
description: "Why ODL is built on panels and hinges, why it is constructive and total, and what was left out on purpose."
---

# Design Rationale

Why ODL looks the way it does. Informative.

## A program, not a drawing

A drawing exchange file holds lines. It cannot say that two walls are equal because they
are opposite sides of the same box, or that a flap is half the width plus the board
thickness. Once the numbers are in the file, the reasons are gone, and a change of size
or board means redrawing. ODL keeps the reasons: sizes are expressions over parameters
and material, and the structure is a graph of named panels.

## Panels and hinges are the primitives

Most dieline tools start from lines and recover panels afterwards. ODL starts from
panels, because everything a package designer talks about is a panel or a relation
between panels: this wall, that dust flap, the flap glued to the back. Attaching a panel
to an edge of another gives its position, its hinge and its place in the fold graph in
one statement. Lines that are not panel boundaries (windows, tear lines, relief scores)
are drawn into panels and move with them.

## One description for flat and folded

The fold graph that lays out the blank is the same graph that folds it. A folding only
adds what the flat drawing cannot know: angles, order and which faces end up together.
Because folds are addressed by panel name, a folding survives every parameter change
that keeps the panels.

Angles are positive toward the inside of the package whichever face is drawn. A designer
thinks "this wall folds up 90°", not "this hinge rotates clockwise about a vector".

## Joins make 3D checkable

A glue seam is a claim: after these folds, this face lies on that face. Stated as a
`join`, the claim can be verified from the geometry. A tube whose glue flap is on the
wrong side, or whose fourth wall is too long, fails a check instead of producing a
plausible picture.

## Stable names, validated selectors

A reference to "the third edge" breaks as soon as a notch adds an edge. ODL refers to
entities by declared names and to their parts by selectors with a defined meaning
(`front.top`, `lid.outer`). A selector that matches nothing or more than one thing is an
error. It is never resolved by position in a list.

## Constructive first, solver later

In this version every value is computed from earlier values. This makes evaluation deterministic,
fast and easy to explain: the same input gives the same output on every processor, and
an error points at one statement. Geometric relations solved by the processor (mate a
tab with a slot, find the clearance) are useful and are reserved for a later level; they
will be added on top without changing what constructive programs mean.

## Total by construction

No recursion, bounded loops, no I/O. Every program terminates. A tool can evaluate
untrusted programs, sample parameter spaces and run generated candidates without a
sandbox for the language itself.

## Written by people and by models

The grammar is small, LALR(1), keyword-led and insensitive to line breaks, so a text
generator can be constrained to emit only valid programs. The language asks for intent
(names, roles, relations, expressions) and leaves dependent coordinates to the
processor. That is the part a person or a model gets right most reliably.

## Line kinds carry their arguments

A perforation is not a style of line; it is a cut length and a tie length. A half cut
has a depth and a face. Putting these on the kind keeps the manufacturing meaning with
the line through every transformation, and lets the folded view show the same thing the
die will make.

## The result is also ODL

The solved profile closes the loop: every program resolves to explicit geometry that is
still a valid program, and every drawing that is imported becomes a program at Level 0.
Tools that compare, store or learn from dielines then deal with one format.

## What was left out on purpose

- **Artwork, print and finishing.** They belong to graphic and prepress tools, which
  derive bleed and safety margins from the cut outline. ODL marks glue areas only.
- **Board catalogues.** A program states the board values its geometry needs; the
  system that evaluates it supplies the board.
- **Imposition.** Nesting blanks on a sheet is a production decision per job.
- **User-defined functions.** Components cover reuse of geometry; expressions stay
  simple enough to check dimensions statically.
- **Implicit geometry.** There is no "auto" outline. If a line is in the die, a
  statement put it there.
