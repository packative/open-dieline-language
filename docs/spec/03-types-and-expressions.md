---
description: "Types, dimension rules, parameters with ranges, derived values, operators and built-in functions."
---

# 3. Types, parameters and expressions

## 3.1 Types

| Type | Values | Written as |
|---|---|---|
| `length` | a distance in mm | `3mm`, `1.5in` |
| `angle` | an angle in degrees | `90deg`, `0.5rad` |
| `time` | a duration in seconds | `1.5s` |
| `number` | a real number | `0.4`, `50%` |
| `int` | an integer | `4` |
| `bool` | `true` or `false` | |
| `enum(a, b, ...)` | one of the listed names | `tuck` |
| `string` | text; never computed | `"PVA"` |
| point | a position or offset, two lengths | `(10mm, 5mm)` |
| list | an ordered sequence | `[a, b, c]` |
| shape | an outline or open path (5.4, 5.5) | `rect(10mm, 5mm)` |
| panel, edge, face, hinge, piece, material | references to declared entities (5.8) | `front`, `front.top` |

The first eight are the types of a design parameter. A component parameter (7.5) may
also be of type `point`, `panel`, `edge` or `material`.

## 3.2 Dimension rules

- `length ± length`, `angle ± angle` and `number ± number` keep their type. Adding a
  length to an angle or to a plain number is an error (E203).
- `length * number`, `number * length` and `length / number` are lengths; the same holds
  for angles. `length / length` is a number.
- `length * length` is an area. An area may be compared with another area, divided by a
  length (giving a length) and passed to `sqrt` (giving a length).
- Comparison needs two values of the same dimension.
- `point ± point` is a point; `point * number` scales it.
- **Plain numbers.** A plain number is a number. Three exceptions make it stand for a
  value with a dimension:
    - the literal `0` has every dimension: `L > 0` is valid;
    - a tuple of plain numbers is a point in millimetres: `(0, 10)`;
    - where a position expects a length (a length argument of a function, the default of
      a `length` parameter, a length attribute), a plain number is read as millimetres;
      where it expects an angle, as degrees; a time, as seconds. This applies to the whole
      value of that position, never to an operand inside arithmetic: `rect(100, 60)` is
      valid, `L + 5` is an error when `L` is a length.
- `int` converts to `number` where needed. `number` converts to `int` only through
  `floor`, `ceil` or `round`.

## 3.3 Parameters

```
param = "param" NAME ":" type "=" expr [ "in" expr ".." expr ] [ STRING ]
```

```odl
param L: length = 300mm in 80mm..1200mm "Inner length"
param window: bool = true "Die-cut window in the front panel"
param opening: enum(tuck, tear) = tuck
```

- A parameter is an input of the design. A caller may override it; otherwise it takes its
  default. The default is required, so every program evaluates on its own.
- The range is inclusive at both ends. A value outside the range is an error (E201).
- The default and the range may use literals and parameters declared earlier, nothing
  else. All parameters are bound before the rest of the body is evaluated (11.1).
- The string is a label for user interfaces.
- Parameters are declared in the design body only, not inside pieces, loops or branches.

## 3.4 Derived values

```odl
let t = board.caliper
let flap = (W + t) / 2
```

`let` names the value of an expression. It cannot be overridden from outside and cannot
be reassigned. A `let` may hold any type, including a shape or a list.

## 3.5 Operators

From lowest to highest precedence:

| Operators | Meaning |
|---|---|
| `if c then a else b` | conditional value |
| `or` | logical or |
| `and` | logical and |
| `not` | logical not |
| `== != < <= > >=` | comparison; not chainable |
| `+ -` | sum, difference |
| `* /` | product, quotient |
| `-x` | negation |
| `a ~ b` | the hinge between panels `a` and `b` (5.8) |
| `e @ t` | the point on edge `e` at `t` (5.8) |
| `x.name`, `x[i]`, `f(...)` | member, index, call |

`@` and `~` bind tighter than arithmetic: write `e @ (L / 2)`, since `e @ L / 2` divides
the point. The position after `@` is never negative.

**Comparing lengths.** Lengths are compared with the drawing `tolerance` `τ` (2.4):
`a == b` when `|a - b| <= τ`; `a <= b` when `a <= b + τ`; `a < b` when `a < b - τ`.
Angles are compared the same way with a tolerance of 0.001°. Numbers are compared
exactly. Division by zero is an error (E210).

## 3.6 Built-in functions

| Function | Result |
|---|---|
| `min(a, b, ...)`, `max(a, b, ...)` | smallest, largest; all arguments of one dimension |
| `clamp(x, lo, hi)` | `x` limited to `lo..hi` |
| `abs(x)`, `sqrt(x)`, `hypot(a, b)` | as usual; `sqrt` of an area is a length |
| `floor(x)`, `ceil(x)`, `round(x)` | integer from a number |
| `mod(a, b)` | remainder with the sign of `b` |
| `sin(a)`, `cos(a)`, `tan(a)` | number from an angle |
| `asin(x)`, `acos(x)`, `atan(x)`, `atan2(y, x)` | angle from numbers or lengths |
| `len(list)` | number of items |
| `distance(p, q)` | length between two points |
| `bounds()`, `bounds(piece)` | bounding box of the current or named piece: `.width`, `.height`, `.min`, `.max` |
| `min_gap(kind_a, kind_b)`, `min_gap(kind_a, kind_b, piece)` | smallest distance between a chain of the first kind and a chain of the second that do not touch each other, in the current or named piece (8.3) |

Shape functions are listed in 5.4. Arguments are positional first, then named
(`extend(15mm, round: 3mm)`). A named argument MUST NOT repeat a positional one.

## 3.7 Evaluation

Expressions have no side effects. The value of a design is fully determined by its
source text, its imports and the parameter values supplied. A processor MUST compute
with at least IEEE 754 double precision.
