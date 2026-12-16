---
description: "Every error and warning code with the condition that raises it."
---

# 12. Diagnostics

A diagnostic has a code, a severity, a message, and the source position (file, line,
column) of the statement that caused it. Errors make the result invalid (11.4); warnings
do not. A processor MAY add its own diagnostics; their codes start with `X`.

## 12.1 Errors

| Code | Raised when |
|---|---|
| E100 | The text does not match the grammar, or a reserved word is declared as a name. |
| E101 | The version line is missing or the version is not supported. |
| E102 | An import cannot be read, or imports form a cycle. |
| E200 | A name is used before it is declared, or declared twice. |
| E201 | A parameter value is outside its range or of the wrong type; a drawn value (3.3) is outside the parameter's range; a caliper is below `0mm` (4.2). |
| E202 | A `require` condition is false. |
| E203 | An operation mixes dimensions or types (3.2); a condition is not a `bool`. An annotation has a wrong type, vertical alignment or display unit (7.2). |
| E204 | A required value is missing: a component argument, the `caliper` of a material, `of` on a piece when the design has several materials, the width of a nick, the lengths of a `perf` or `perf_crease`; a design that resolves to no piece. |
| E205 | A statement is not allowed where it stands: a `nick` when the process says `nicks: none`, a `piece` block beside geometry of the implicit piece, a `split` in a group, a `fit` of a counted piece without an index, an option given twice, a `piece` in a block that is not directly in the design, a block that mixes pieces with geometry, a design used as a component that declares a `piece`, a `wrap`, `free` or `relate`. |
| E210 | Division by zero, or a function argument outside its domain, or a dimension digit count outside `0..9`. |
| E220 | A selector matches nothing. |
| E221 | A selector matches more than one thing. |
| E230 | Unknown line kind, or an unknown argument of a kind. |
| E231 | A kind is not allowed in its position: a kind that cannot fold on a hinge. |
| E240 | A design exceeds a limit of the processor (11.1). |
| E241 | A component, or a design used as one, uses itself, directly or through others. |
| E242 | Two passes of a loop declare the same name. |
| E243 | The alternatives of a conditional `use` are not placed the same way. |
| E250 | A `check` condition is false. |
| E260 | The relations of a design have no common solution inside the ranges of its free values. |
| E262 | A `relate` names an entity or a folding that does not exist, or gives a function operands of the wrong kind. |
| E263 | The topology of a design depends on a free value. |
| E264 | A design has `free` or `relate` and the processor is below Level 3. |
| E301 | A panel outline is not closed, or crosses or touches itself. |
| E302 | Two panels of a piece overlap in the flat. |
| E303 | A shape function cannot build its shape from the given values. |
| E304 | A hinge does not lie on the boundary of both its panels; runs between two panels are not on one line or overlap; a cut removes part of a hinge; two coinciding outline segments state different kinds. |
| E305 | The fold graph of a piece is not connected. |
| E306 | A cut shape separates a panel into two regions. |
| E307 | A curved hinge crosses itself or its chord, has an inflection, has a corner between two of its segments, or ends where it starts. |
| E308 | A `split` path crosses a hinge or a line of the panel. |
| E310 | The outline path of an attached panel does not run from `(b, 0)` to `(0, 0)`. |
| E311 | A slit leaves its panel. |
| E312 | A part of an edge given with `from ... to` is out of range, or overlaps the part another panel is attached to. |
| E313 | A mirrored panel has no edge to attach to: the reflection of its hinge does not lie on one edge of the same panel. |
| E314 | A `wrap` covers a piece that is a wrap or is declared later, names an edge that is not a free edge of the covered piece or cannot carry a turn-in, or has turn-ins that overlap. |
| E315 | A `merge` names panels of different pieces, a panel twice, panels that are not connected through shared boundary, two panels that a hinge joins, or, in a group, a panel outside the group. |
| E330 | A nick is not on a `cut` line. |
| E401 | A hinge is folded twice in one step, two runs between the same panels get different angles, or a folding has two `fold all`. |
| E402 | A fold angle is outside `-180deg..180deg`. |
| E403 | A folding names a base panel twice for one piece, or a base that is not a panel. |
| E404 | `slides_into` cannot determine the slide axis and `along` is not given. |
| E405 | A piece moves in more than one fit, fits form a cycle, or a `fit` moves a wrap. |
| E420 | A closing hinge does not reach its stated angle (Level 2). |
| E421 | A join does not hold at the end of a step (Level 2). |
| E422 | A join has operands of the wrong kind: a face with an edge, or `through` without a tab panel and a slot. A slit of a `crosses` fit is not a straight cut from the outline. |

## 12.2 Warnings

| Code | Raised when |
|---|---|
| W201 | A parameter is drawn at a value other than the one it was given (3.3). The message gives both values. |
| W261 | No relation depends on a free value; it keeps its start. |
| W310 | Linework drawn in a panel leaves the piece. |
| W311 | A spike of an outline, a run that encloses no area (5.9), was removed. |
| W320 | A free outline segment has a kind other than `cut` or `untooled`. |
| W314 | A turn-in of a wrap is deeper than the panel it folds onto. |
| W321 | A drawn line of a folding kind crosses a `cut` line. |
| W410 | A folding names a panel or hinge that does not exist for the current parameter values. |
| W420 | A hinge folds against the direction its kind is made for. |
| W422 | Two panels pass through each other in the final state (Level 2). |
| W423 | A join is not verified because one of its panels hangs behind a curved hinge. |

## 12.3 Reporting

A diagnostic for a failed comparison SHOULD give the values of both sides:

```
carton.odl:71:3: E250 check failed: min_gap(cut, crease) >= 1.5mm
  left side: 1.2mm (between `window` and hinge `right`)
  right side: 1.5mm
```

Machine-readable diagnostics are part of the resolved dieline (11.2), so a tool that
edits or generates programs can act on them.
