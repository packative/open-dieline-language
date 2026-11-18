---
description: "require for inputs, built-in geometry rules, check for results, and the reserved solver level."
---

# 8. Requirements and checks

ODL separates three questions: are the inputs acceptable, is the geometry well formed,
and does the result meet the designer's intent.

## 8.1 Requirements

```odl
require W <= L "W is the shorter side of the case"
```

`require` states a condition on parameters and derived values. It is evaluated where it
stands, before any geometry that follows. If it is false, evaluation stops with error
E202 and the message. A requirement refers to values only, never to geometry.

Requirements are the declared domain of a parametric design: a tool that searches or
samples parameter values uses them, together with parameter ranges, to stay inside it.

## 8.2 Built-in rules

Chapter 5.9 lists what a processor verifies for every program without being asked:
closed outlines, no overlap in the flat, hinges on shared boundaries, a connected fold
graph. These failures are errors; two of the rules give warnings (W310, W321). None can
be switched off.

## 8.3 Checks

```odl
check front.top.length == back.top.length "Opposite walls are equal"
check min_gap(cut, crease) >= 1.5mm
check bounds().width <= 1020mm "Blank fits the press sheet"
```

`check` states a condition on the result. All checks are evaluated after the geometry of
their piece is complete, whatever their position. A false check is reported (E250) with
its message and the values of both sides of a comparison; it does not stop evaluation,
so one run reports every failed check. A resolved dieline with a failed check is marked
invalid (11.4).

A check may name only what is declared before it in the text (2.6). A check outside any
piece of a multi-piece design may refer to panels of all pieces; `bounds()` and
`min_gap()` then need a piece argument.

`min_gap(a, b)` measures between **chains**. A chain is all the linework of one kind
that is connected end to end: the whole cut outline of a blank is one chain, a window is
another. Pairs of chains that touch are ignored: a crease ends on the outline, and that
is not a gap. What remains is what matters to the die maker, for example a window cut
close to a crease.

## 8.4 Free values and relations (Level 3)

Everything else in ODL is constructive: a size is an expression of parameters, computed
in declaration order. Some intent is a condition on the result instead. A locking tab
must meet its slot after folding; the author should not have to derive the slot position
by hand. A **free value** is a value the processor chooses, and a **relation** is a
condition it must make true.

```
free   = "free" NAME ":" type "=" expr "in" bound ".." bound [ string ]
relate = "relate" expr [ "in" NAME ] [ string ]
```

```odl
free slot_x: length = L - 2mm in L - 10mm..L "Slot position"

draw cut slot in base = path {
  move (slot_x, 10mm)
  line to (slot_x, 10mm + tab_w)
}

relate mate(tab, slot) in erect
```

Both statements stand directly in a design. They need a Level 3 processor; a processor
below Level 3 MUST reject a design that has them (E264).

**Free values.** A free value has the type `length`, `angle` or `number`, a starting
value and a range, both ends given. It is used in expressions like a `let`, from its
declaration on. The topology of a design MUST NOT depend on one: a free value MUST NOT
occur in a condition of an `if`, a bound or list of a `for`, a `count`, an index or a
conditional `use` (E263).

**Relations.** The expression of a `relate` is a `bool`. It may be any comparison, and
it may use these functions:

| Function | True when |
|---|---|
| `mate(tab, slot)` | The slot join of the tab panel through the slot line would verify (9.6). Needs `in`. |
| `align(a, b, axis: x)` | The two points have the same coordinate on the axis, `x` or `y`, in the flat. |
| `symmetric(a, b, about: line)` | Entity `b` is the mirror image of entity `a` about the line (5.11), in the flat. |
| `clearance(a, b)` | Not a `bool` but a length: the smallest distance between two panels or two pieces. Compared with a length: `clearance(insert, tray) >= 1.5mm`. Needs `in` for the folded state. |

With `in <folding>`, the relation is evaluated in the final state of that folding, with
the positions of the reference model (9.4) and the folding's `tolerance`. Without it,
the relation is evaluated on the flat blank with the drawing `tolerance` (5.10). A
string after a relation is its message, as for `require`.

**Solving.** A Level 3 processor solves a design after it has bound the parameters
(11.1):

1. It evaluates the design with every free value at its start.
2. If a relation does not hold, it looks for values of the free values, each inside its
   range, for which every relation holds.
3. Of all solutions it takes the one nearest the starting values: the smallest sum of
   squared differences, each divided by the width of its range. A solved value is
   reported rounded to the drawing `precision`.
4. `require`, the built-in rules and `check` are then evaluated on the solved design, as
   for any other.

Errors: the relations have no common solution inside the ranges (E260; the message names
relations that cannot hold together); a `relate` names an entity or folding that does
not exist, or gives a function operands of the wrong kind (E262). A free value that no
relation depends on keeps its start (W261).

The resolved dieline lists every free value with its start, range and solved value
(11.2). The solved profile has no free values and no relations: they are solved.
