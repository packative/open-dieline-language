# Proposal 0010: Drawn values of parameters (target: 0.5)

Status: accepted into draft 0.5. Where this text differs from the specification, the
specification holds. The open questions are decided as follows, each by the reasoning of
this proposal:

1. The drawn value is not exempt from the range check (E201). A limit that leaves the
   range is a defect of the design, not of the input. The range is the one evaluated at
   binding, so that every expression of the step reads the bound values and the order of
   the parameters does not matter.
2. W201 is reported for every parameter whose drawn value differs from the bound value.
   The language has no notion of an automatic value. A processor reports it; a tool
   decides how to show it, and may leave it out for a value the design reads as "choose
   for me". The resolved dieline records both values, so a tool can tell.
3. `drawn at` is allowed on parameters of every type. The expression has the type of the
   parameter (E203), which is all the rule needs; an option that cannot be drawn at the
   given sizes may be drawn as another. For a length, W201 uses the drawing `tolerance`;
   for other types, any difference.

Points this text leaves open, decided in the specification:

- `drawn at` may use functions and the `if ... then ... else` expression as well as
  literals, materials and parameters; not a `let`, a `table` or an `output` (E200).
- A design used as a component (7.5) draws the arguments of its instances the same way;
  W201 names the parameter as `<instance>.<parameter>`.
- The resolved dieline writes `drawn` for every parameter with `drawn at`, also when the
  two values are equal. Its schema becomes `urn:odl:schema:0.5:resolved`.
- The evaluation step is step 3 of 11.1; the later steps are renumbered.

## Motivation

A parameter often has a limit that depends on another one. A flap can be no taller than
the wall it closes; a corner radius no larger than half the side it rounds; a glue flap
no narrower than a minimum. Parametric templates handle this by **drawing** the value at
the limit when the entered value passes it, and telling the user:

```text
if H2 > H1: H2 = H1        # the flap is drawn at the height of the wall
```

The user entered 40 mm, the drawing shows 29 mm, and the tool says "H2 is drawn at
29 mm (entered 40 mm)". The design stays valid; the entered value is kept, so the drawing
follows when `H1` grows again.

An existing template library of about 500 parametric dielines was checked. It has 216
such limits in 138 templates:

| The limit names | Limits |
|---|---|
| Parameters declared earlier only | 122 |
| A value computed from parameters | 82 |
| A parameter declared later | 12 |

Seven templates chain them: a limited value limits another. Most limits clamp to a bound
(`if H2 > H1: H2 = H1`); others move the value elsewhere (`if D2 > D1: D2 = D1 - 20`,
`if G < 5: G = g`).

ODL has three ways to come near this, and none is the same:

- **A range** that names an earlier parameter, `param H2: length = 20mm in 0mm..H1`,
  makes a value beyond the limit an error (E201). The design does not evaluate at all.
- **A `let`**, `let h2 = min(H2, H1)`, draws the right geometry if every statement uses
  `h2` instead of `H2`. But nothing ties `h2` to the parameter: a tool cannot show that
  `H2` is drawn at another value, and `show_when`, checks and outputs that name `H2`
  read the entered value.
- **An extension attribute**, `{ x_drawn: min(H2, H1) }`, is carried through unchanged
  (2.3). It is not evaluated as a limit, a name in it is read as a word where a value is
  expected (2.6), and a processor that knows nothing of it draws the entered value.

## Proposed change

A parameter may state the value it is drawn at:

```text
param H2: length = 20mm in 0mm..* drawn at min(H2, H1) "Flap height"
```

- `drawn at <expr>` stands after the range. The expression has the type of the
  parameter (E203) and may use literals, materials and every parameter of the design,
  declared before or after this one.
- **Evaluation.** A new step between binding (11.1, step 2) and the body: every `drawn
  at` expression is evaluated, each with every parameter at the value it was bound to.
  Then each such parameter takes its drawn value. Everything after this step, the body,
  `show_when`, checks and outputs, sees the drawn value. Because every expression reads
  the bound values, the order of the parameters does not matter, and a chain is written
  out: `drawn at min(A, min(B, C))`.
- The bound value is checked against the range, as today (E201). The drawn value is
  checked against the range too (E201): a limit that leaves the range is a defect of the
  design, not of the input.
- When the drawn value differs from the bound value, beyond the drawing `tolerance` for a
  length, the processor reports the warning W201, with both values. The design stays
  valid.
- A caller supplies the bound value only. There is no way to supply a drawn value.
- The resolved dieline records, for such a parameter, the bound `value` and the `drawn`
  value. The solved profile has no parameters and is unchanged.

A limit that names a computed value is written with the expression: `drawn at min(r,
b2 / 2 - ch)` where the template had a local `b2`. A `let` is part of the body and is
not visible to `drawn at`.

## Change to the grammar

```text
param: "param" NAME ":" type "=" expr ["in" bound ".." bound] ["drawn" "at" expr] lstring? attr_block?
```

`drawn` becomes a reserved word and is added to `any_name`.

## Change to the chapters

| Chapter | Change |
|---|---|
| 1.6 Reserved words | `drawn` |
| 3.3 Parameters | `drawn at`: the expression, the order of evaluation, the range check, W201 |
| 11.1 Evaluation | A step after binding: drawn values |
| 11.2 The resolved dieline | A parameter records its drawn value |
| 12 Diagnostics | New W201; E201 also covers a drawn value outside the range |
| Schema | `drawn` on a parameter of `design.parameters` |

### Codes

| Code | Raised when |
|---|---|
| W201 | A parameter is drawn at a value other than the one it was given. |

## Example: before and after

Today, in ODL 0.4:

```odl
odl 0.4

design folder "Folder with a flap" {
  param H1: length = 60mm in 20mm..400mm "Wall height"
  param H2: length = 40mm in 0mm..* "Flap height"
  let h2 = min(H2, H1)
  panel wall: wall = rect(120mm, H1)
  panel flap: flap = extend(h2) on wall.top
  output flap_drawn = h2 "Flap height as drawn"
}
```

With `H1 = 30mm` the flap is drawn 30 mm tall, but the parameter `H2` still reads 40 mm,
and a tool has only an unrelated output to show.

With this proposal:

```text
odl 0.5

design folder "Folder with a flap" {
  param H1: length = 60mm in 20mm..400mm "Wall height"
  param H2: length = 40mm in 0mm..* drawn at min(H2, H1) "Flap height"
  panel wall: wall = rect(120mm, H1)
  panel flap: flap = extend(H2) on wall.top
}
```

With `H1 = 30mm` the flap is 30 mm tall, `H2` reads 30 mm everywhere in the design, the
resolved dieline records `"H2": {"value": 40, "drawn": 30, ...}`, and the processor
reports W201: `H2` is drawn at 30 mm, given 40 mm.

## What it breaks

`drawn` becomes a reserved word: a program that uses it as a name must rename it.
Nothing else changes; a parameter without `drawn at` behaves as today.

## Not proposed

- **A limit as a range option** (`in 0mm..H1 clamp`). It covers clamping to a bound but
  not a limit that moves the value elsewhere, and ranges may name only earlier
  parameters.
- **Limits that read `let` values.** A `let` may depend on geometry, which depends on
  the drawn values; allowing it would make the order of evaluation circular.
- **A message per limit.** W201 names the parameter and both values; a tool words it.

## Open questions

1. Should the drawn value be exempt from the range check, so that a design may draw a
   parameter outside its own range?
2. Should W201 be silent when the bound value is a designated "automatic" value, such as
   0 for a parameter whose 0 means "choose for me"? A template library has such
   parameters; the language has no notion of an automatic value.
3. Should `drawn at` be allowed on parameters of every type, or on numeric ones only?
