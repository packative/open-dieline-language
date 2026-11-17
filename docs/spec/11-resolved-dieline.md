---
description: "Evaluation order, the resolved dieline and its JSON form, validity, and the solved profile."
---

# 11. Evaluation and the resolved dieline

## 11.1 Evaluation

A processor evaluates a design for a set of parameter values in this order:

1. **Parse** the file and its imports (errors E1xx).
2. **Bind parameters**: each takes the supplied value or its default; ranges are checked
   in declaration order (E201).
3. **Evaluate the body** in source order: `let`, `require`, materials, and geometry
   statements. Loops and conditions are expanded; components are instantiated. Each
   panel, hinge and line is computed when its statement is reached, so a statement sees
   exactly the entities declared before it.
4. **Apply cuts**: closed `cut` shapes are subtracted from panels (7.1), in source order.
5. **Verify the built-in rules** (5.9).
6. **Evaluate checks** (8.3).
7. **Evaluate foldings** (chapter 9); at Level 2, verify them.

Steps 1 to 5 stop at the first error. Steps 6 and 7 report every failure.

The result is the same for the same source, imports and parameter values, on every
conforming processor, up to the drawing `precision`.

## 11.2 The resolved dieline

The resolved dieline is the full result of an evaluation: no parameters, no expressions,
no components, only named geometry.

| Part | Content |
|---|---|
| Design | name, title, ODL version, metadata, drawing settings, parameter values used |
| Materials | every attribute, defaults filled in |
| Pieces | name, material, bounding box |
| Panels | name, role, piece, outline as segments with kinds, holes |
| Hinges | name, the two panels, kind with arguments, line segments |
| Lines | name, kind with arguments, owner panel or piece, geometry |
| Nicks | position, width, the line they sit on |
| Foldings | base panels, steps with the angle of every hinge after each step, joins, fits |
| Process | every attribute |
| Diagnostics | errors and warnings, each with code, message and source position |

Names of entities created by a component instance are written `instance.name`; indexed
names are written `name[i]` or `name[entity]`.

## 11.3 JSON form

The interchange form of a resolved dieline is JSON, described by
[`schema/odl-resolved.schema.json`](../reference/schema.md). Lengths are
millimetres, angles degrees, times seconds. Geometry is given as segments:

```json
{"type": "line", "from": [0, 0], "to": [100, 0]}
{"type": "arc", "from": [100, 60], "to": [90, 70], "center": [90, 60], "ccw": true}
{"type": "bezier", "from": [0, 0], "c1": [10, 0], "c2": [20, 10], "to": [20, 20]}
```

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

1. One `piece` block per piece, in source order; panels, then hinges, then lines, then
   nicks, each in source order. `blank` is written explicitly.
2. Every panel is a free panel with a `path` outline in the piece frame, starting at the
   vertex with the smallest y, then smallest x, running counter-clockwise.
3. Holes and notches are already applied to outlines; a hole is written as a closed
   `draw cut` line in its panel.
4. Coordinates are plain numbers in millimetres, rounded to the drawing `precision`,
   without trailing zeros. Fold angles keep the `deg` suffix.
5. Names from component instances replace `.` with `__`; indexed names replace `[i]`
   with `_i` (`vent[2]` becomes `vent_2`, `top[front]` becomes `top_front`).
6. Metadata, drawing settings, materials and process are written with every attribute.
   Parameters, `let`, `require` and `check` are not written.
7. Foldings are written with one `fold` per hinge and step, joins after the step they
   follow.

The solved profile is also the target of importers: a drawing with typed lines but no
parameters becomes a Level 0 program, which can later be raised to Level 1 by hand or by
a tool that recognises its structure.
