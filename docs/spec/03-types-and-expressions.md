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
| line | an infinite straight line, from `axis(point, angle)` or an edge (5.11) | `axis(base.center, 90deg)` |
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
    - a position along an edge, after `@` and in `from ... to`, is the exception to the
      exception: there a plain number is a fraction of the edge's length (5.3, 5.8).
- `int` converts to `number` where needed. `number` converts to `int` only through
  `floor`, `ceil` or `round`.

## 3.3 Parameters

```
param = "param" NAME ":" type "=" expr [ "in" ( expr | "*" ) ".." ( expr | "*" ) ]
        [ "drawn" "at" expr ] [ string ] [ attributes ]
```

```odl
param L: length = 300mm in 80mm..1200mm "Inner length" { role: length, group: "Main" }
param window: bool = true "Die-cut window in the front panel"
param opening: enum(tuck "Tuck end", tear "Tear open") = tuck
```

- A parameter is an input of the design. A caller may override it; otherwise it takes its
  default. The default is required, so every program evaluates on its own.
- The range is inclusive at both ends. A value outside the range is an error (E201).
  `*` leaves a side open: `in 5mm..*` has a minimum only, `in *..50mm` a maximum only.
- The default and the range may use literals and parameters declared earlier, nothing
  else. All parameters are bound before the rest of the body is evaluated (11.1).
- The string is a label for user interfaces. Each value of an `enum` may have a label of
  its own, after its name.
- Parameters are declared in the design body only, not inside pieces, loops or branches.

### Drawn values

A parameter may state the value it is drawn at, when that differs from the value it was
given. A template draws a flap no taller than the wall it closes, a radius no larger than
half the side it rounds:

```odl
param H1: length = 60mm in 20mm..400mm "Wall height"
param H2: length = 40mm in 0mm..* drawn at min(H2, H1) "Flap height"
```

- `drawn at <expr>` stands after the range. The expression has the type of the
  parameter (E203). It may use literals, functions, materials and every parameter of the
  design, declared before or after this one; nothing else (E200). A `let`, a `table` or
  an `output` is part of the body and is not visible to it.
- After binding (11.1, step 2) every `drawn at` expression is evaluated, each with every
  parameter at the value it was bound to. Then each such parameter takes its drawn value.
  Everything after this step, the body, `show_when`, checks and outputs, sees the drawn
  value. Because every expression reads the bound values, the order of the parameters
  does not matter, and a chain is written out: `drawn at min(A, min(B, C))`.
- The bound value is checked against the range at binding (E201). The drawn value is
  checked against the same range, as it was evaluated at binding (E201): a limit that
  leaves the range is a defect of the design, not of the input.
- When the drawn value differs from the bound value, the processor reports the warning
  W201 with both values; for a length, only when they differ by more than the drawing
  `tolerance` (2.4). The design stays valid. A tool decides how to show the warning, and
  may leave it out for a value that the design reads as "choose for me".
- A caller supplies the bound value only; there is no way to supply a drawn value. A
  design used as a component (7.5) draws the arguments of the instance the same way.
- `drawn at` is allowed on a parameter of every type. An `enum` option that cannot be
  drawn at the given sizes may be drawn as another: `drawn at if L < 100mm then plain
  else lock`.
- The resolved dieline records, for a parameter with `drawn at`, the bound `value` and
  the `drawn` value (11.2).

Attributes of a parameter. They are hints for tools and never change evaluation: a
parameter that is not shown still has its value.

| Key | Type | Meaning |
|---|---|---|
| `role` | `length`, `width`, `height`, `caliper` | Marks a main dimension of the package. At most one parameter per role. A tool offers these first and can link them across designs. |
| `group` | string | The heading under which a tool lists the parameter. |
| `show_when` | bool expression | A tool shows the parameter only while this holds. It may use parameters declared earlier. |
| `step` | same type as the parameter | The increment a tool offers when the user changes the value. |

### Outputs

```odl
output blank_width = bounds().width "Blank width"
```

`output` declares a value a tool shows read-only: a blank size, a computed count, an
allowance. It is evaluated after the geometry is complete, like a `check` (8.3), and may
name only what is declared before it. Only a `check` or another `output` may name an
output (E200 otherwise): nothing that shapes the geometry can depend on one. In a design
of several pieces, `bounds()` in an output needs a piece argument, as in a check.
Outputs are part of the resolved dieline (11.2).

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
| `panel_at(point)`, `hinge_at(point)`, each also with a piece as second argument | the panel whose interior contains the point of the piece frame (a point on a boundary matches none, E220); the hinge within the drawing `tolerance` of it (E221 when several are). The piece is required when the design has more than one. |
| `axis(point, angle)` | the line through the point at the angle, for `mirror` (5.11) |
| `bounds()`, `bounds(piece)` | bounding box of the current or named piece: `.width`, `.height`, `.min`, `.max` |
| `min_gap(kind_a, kind_b)`, `min_gap(kind_a, kind_b, piece)` | smallest distance between a chain of the first kind and a chain of the second that do not touch each other, in the current or named piece (8.3). A kind argument may be `fold_line`: every line of a kind that can be a hinge. When no pair remains the result is infinite: larger than every length |

Shape functions are listed in 5.4. Arguments are positional first, then named
(`extend(15mm, round: 3mm)`). A named argument MUST NOT repeat a positional one.

## 3.7 Evaluation

Expressions have no side effects. The value of a design is fully determined by its
source text, its imports and the parameter values supplied. A processor MUST compute
with at least IEEE 754 double precision.

## 3.8 Tables

```odl
table allowance {
  e_flute: { length: 2mm, width: 2mm, height: 4mm }
  b_flute: { length: 3mm, width: 3mm, height: 6mm }
}
```

A table is a constant indexed by a name. `allowance[grade].length` takes the row whose
key equals the value of the `enum` parameter `grade`, then the entry `length`; a key
written directly works too: `allowance[b_flute].height`. A row is a block of named
values, each a literal or an expression over parameters declared earlier. A missing row
or entry is an error (E220). Tables hold what would otherwise be chains of conditions:
allowances by board grade, sizes by standard.

## 3.9 Component defaults

`<component>.defaults.<parameter>` is the default value of a parameter of a component
(7.5), or of an imported design used as one, when it has a default that uses no other
parameter (E220 otherwise). A design
uses it to lay out its own panels around an instance without repeating a number.
