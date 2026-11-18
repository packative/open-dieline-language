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

## 8.4 Reserved: solver-aided relations (Level 3)

ODL 0.4 is constructive: every size is computed from parameters by expressions, in
declaration order. A later version adds values the processor solves for, and relations
it must satisfy:

```
free gap: length in 0.5mm..3mm
relate mate(tab, slot)
relate symmetric(left_flap, right_flap, about: front.center)
```

The words `free`, `relate`, `mate`, `align`, `symmetric` and `clearance` are set aside
for this. A program SHOULD NOT use them as names.
