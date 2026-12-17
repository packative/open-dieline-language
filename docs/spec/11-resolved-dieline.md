---
description: "Evaluation order, the resolved dieline and its JSON form, validity, and the solved profile."
---

# 11. Evaluation and the resolved dieline

## 11.1 Evaluation

A processor evaluates a design for a set of parameter values in this order:

1. **Parse** the file and its imports (errors E1xx).
2. **Bind materials and parameters**: supplied material values replace the stated
   ones (4.5); then the parameters, in declaration order: each takes the supplied value or its
   default, and its range is checked (E201).
3. **Draw parameters**: every `drawn at` expression is evaluated with every parameter
   at its bound value; then each such parameter takes its drawn value, which is checked
   against its range (E201). A drawn value that differs from the bound value is W201
   (3.3).
4. **Solve**, at Level 3, when the design has free values: find their values so that
   every relation holds (8.4). Steps 5 and 8 are repeated as the search needs.
5. **Evaluate the body** in source order: `let`, `require`, materials, and geometry
   statements. Loops and conditions are expanded; components are instantiated. Each
   statement takes effect where it stands, closed cuts included (7.1), so a statement
   sees exactly the geometry that the statements before it made. A value therefore
   depends on where it is computed: a `let` that reads `p.area` before a window is cut
   gets the area without the window.
6. **Verify the built-in rules** (5.9) on the finished geometry.
7. **Evaluate checks and outputs** (8.3, 3.3) on the finished geometry.
8. **Evaluate foldings** (chapter 9); at Level 2, verify them.

Steps 1 to 6 stop at the first error. Steps 7 and 8 report every failure.

The result is the same for the same source, imports and parameter values, on every
conforming processor, up to the drawing `precision`.

**Limits.** So that evaluating a program from an unknown source is safe, a processor MAY
refuse a design that exceeds 10 000 loop passes in total, 100 000 entities, 10 000
segments in one path or 64 levels of component use (E240), and MUST refuse imports from
outside its working tree (2.1). ODL has no other way to consume resources: no recursion,
no I/O, no unbounded loop.

## 11.2 The resolved dieline

The resolved dieline is the full result of an evaluation: no parameters, no expressions,
no components, only named geometry.

| Part | Content |
|---|---|
| Design | name, title, ODL version, metadata, drawing settings, parameters (value given, drawn value, label, range, attributes), free values (start, range, solved value), outputs |
| Materials | every attribute, defaults filled in |
| Pieces | name, material, bounding box |
| Panels | name, role, piece, outline as segments with kinds, holes |
| Hinges | name, the two panels, kind with arguments, line segments |
| Lines | name, kind with arguments and class, owner panel or piece, geometry |
| Nicks | position, width, the line they sit on |
| Foldings | base panels, steps with the hinges that move in each and the angle each reaches, joins, fits |
| Texts | name, string, position, height, owner |
| Dimensions | name, the two points, offset, label |
| Process | every attribute |
| Diagnostics | errors and warnings, each with code, message and source position |

Names of entities created by a component instance are written `instance.name`; indexed
names are written `name[i]` or `name[entity]`. Extension attributes (2.3) and custom
kinds (6.5) are carried unchanged.

Every physical line appears once as tooling: where the outlines of two panels run along
each other, the two coinciding segments are one line, with the kind they both state
(E304 when they state different kinds; a segment that states none states `cut`). The
line is listed with the panel declared first; a hinge is listed under hinges and is not
repeated as a tooled segment of the two outlines it lies on. An exporter writes the
free outline segments, the hinges and the drawn lines, and nothing twice.

## 11.3 JSON form

The interchange form of a resolved dieline is JSON, described by
[`schema/odl-resolved.schema.json`](../reference/schema.md). Lengths are
millimetres, angles degrees, times seconds. Geometry is given as segments:

```json
{"type": "line", "from": [0, 0], "to": [100, 0]}
{"type": "arc", "from": [100, 60], "to": [90, 70], "center": [90, 60], "ccw": true}
{"type": "bezier", "from": [0, 0], "c1": [10, 0], "c2": [20, 10], "to": [20, 20]}
```

The material attribute `name` is written as `trade_name`, since `name` is the material's
own name. An infinite number is written as the string `"infinity"`.

A parameter with `drawn at` (3.3) records the value it was given as `value` and the
value the design was drawn with as `drawn`, also when the two are equal:

```json
"H2": {"type": "length", "value": 40, "drawn": 30, "label": "Flap height"}
```

For annotations (7.2), preserve `valign` on a text and `unit` and
`decimals` on a dimension as optional fields. Omit settings the author
left out. Write `mirrored: true` on reflected text. The local x axis is
reversed before the rotation at the anchor point. Preserve both dimension
endpoints in millimetres and any literal label. A generated number MUST
NOT replace the measurement with a literal label, including in the solved
profile (11.5).

Each fold angle carries its `source`: `authored` (written in the program), `default`
(from a hinge `angle` attribute or flat), or `derived` (proposed by the processor, 9.2).

## 11.4 Validity

A resolved dieline is **valid** when evaluation raised no error and no check failed. A
processor that writes manufacturing files MUST refuse an invalid dieline unless the user
overrides it explicitly.

## 11.5 The solved profile

The solved profile is the resolved dieline written as ODL: Level 0 constructs only
(0.4). Every program can be rewritten into it, and it evaluates to the same resolved
dieline.

```odl
design folder "Two-panel folder, solved" {
  piece blank {
    panel cover = path { move (0, 0) line to (100, 0) line to (100, 70) line to (0, 70) close }
    panel flap = path { move (100, 0) line to (180, 0) line to (180, 70) line to (100, 70) close }
    hinge spine: cover ~ flap as crease
  }
  folding closed {
    base: cover
    step { fold spine to 180deg }
  }
}
```

Canonical form, so that two processors write the same text for the same dieline:

1. One `piece` block per piece, in source order; panels, then holes (closed `draw cut`
   lines), then hinges, then other lines, then texts, then dimensions, then nicks, each
   in source order. `blank` is written explicitly.
2. Every panel is a free panel with its role and a `path` outline in the piece frame,
   a merged panel (5.13) too, under its own name and with the outline of the union,
   starting at the vertex with the smallest y, then smallest x, running
   counter-clockwise; an outline without a vertex starts at its lowest point. Its frame
   is then the piece frame. The path holds no `if` or `for` block, and only the pieces
   that exist are written. Every named edge is written with `as`, so that selectors on
   `outer`, `side_a` or a path label still resolve; an edge that a cut interrupted is
   written as its first remaining segment with the name.
3. Holes and notches are already applied to outlines; a hole is written as a closed
   `draw cut` line `in` its panel, also when the source drew it at piece level, so that
   it does not remove a panel that stands in the window. A drawn line keeps the start point it was written with.
4. Coordinates are plain numbers in millimetres, rounded to the drawing `precision`,
   without trailing zeros. Fold angles keep the `deg` suffix. An arc is written with
   `bulge`, to 12 significant digits: a radius is ill-conditioned near a semicircle.
5. Names are written as in the resolved dieline. A declaration may therefore carry a
   qualified or indexed name: `panel top.lid = ...`, `panel flap[front] = ...` (2.7).
6. Every hinge is written as `hinge <name>: <a> ~ <b> as <kind>`. When it does not cover
   the whole shared boundary (a `relief`, an inset flap, a part of an edge) it is
   written with `along <path>` and without a `relief` attribute. A hinge keeps its
   name; because hinges have their own namespace (2.6) it may equal the name of a panel.
7. Groups, mirrors, merges and `follow` are written out: every entity appears under its
   qualified name, every outline with its own segments. Strings keep their translations.
8. Metadata, drawing settings, materials and process are written with every attribute.
   The attribute block of every statement is written, extension attributes included.
   Parameters, outputs, tables, `let`, `require` and `check` are not written.
9. Foldings are written with one `fold` per hinge and step, joins after the step they
   follow, without `if`, `all` or `defaults`.

**What a round trip keeps.** Resolving the solved profile gives the same geometry,
kinds, names of entities, attributes and foldings. It does not give back the source
program's selectors in every case: an edge that a cut interrupted or a fillet shortened
is written as it now is, so its `length` and `@` positions differ from the declared
ones, and edge names that came from a followed path (`instance.label`) are not written.
In the JSON form a word and a string are both JSON strings; a writer of the solved
profile tells them apart by the key.

The solved profile is also the target of importers: a drawing with typed lines but no
parameters becomes a Level 0 program, which can later be raised to Level 1 by hand or by
a tool that recognises its structure.
