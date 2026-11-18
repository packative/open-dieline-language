# Proposal 0006: Solver-aided relations (Level 3) (target: 0.5)

Status: proposed.

## Motivation

ODL 0.3 is constructive: every length is an expression of parameters, evaluated in
order (8.4). Some design intent is not an expression but a condition on the result. A
locking tab must meet its slot after folding; the designer does not want to derive the
slot position by hand from three wall heights and two calipers. Today the position is
computed by the author and checked by a join. A relation lets the processor compute it.

## Proposed additions

### 1. Free values

```text
free slot_x: length in 10mm..80mm = 40mm
```

A free value has a type, a range and a starting value. It is used in expressions like a
`let`. The processor chooses its value.

### 2. Relations

```text
relate mate(lock_tab, lock_slot) in erect
relate align(handle.center, lid.center, axis: x)
relate symmetric(left_flap, right_flap, about: front.center)
relate clearance(insert, tray) >= 1.5mm in packed
relate tuck.depth == 0.6 * W
```

| Relation | Holds when |
|---|---|
| `mate(tab, slot) in F` | In the final state of folding `F`, the slot join of the two would verify (9.6). |
| `align(a, b, axis: x or y)` | The two points have the same coordinate on the axis, in the flat. |
| `symmetric(a, b, about: line or point)` | Entity `b` is the mirror image of `a` in the flat. |
| `clearance(a, b) >= d in F` | In the final state of `F`, the two panels or pieces are at least `d` apart. |
| a comparison | An ordinary boolean expression over free values and results. |

### 3. Solving

Normative, so that results are reproducible:

- A design with free values is solved after parameters are bound and before checks run.
- The processor finds values of the free values, inside their ranges, for which every
  relation holds within the drawing tolerance (flat relations) or the folding tolerance
  (relations `in` a folding).
- If several solutions exist, the one nearest the starting values wins, by the sum of
  squared differences, each scaled by the width of its range.
- The topology of the design MUST NOT depend on a free value: a free value may not occur
  in a condition, a loop bound, a count or a selector (E263).
- The resolved dieline lists each free value with its solved value. The solved profile
  contains no free values and no relations.

### Codes

| Code | Raised when |
|---|---|
| E260 | The relations have no solution inside the ranges. The message names the relations that cannot hold together. |
| E261 | A free value is not determined: the relations leave it free. Reported with the value kept at its start (warning W261 when the design is otherwise valid). |
| E262 | A relation names an entity or folding that does not exist, or operands of the wrong kind. |
| E263 | The topology depends on a free value. |

Grammar sketch:

```text
free: "free" NAME ":" type ["in" bound ".." bound] ["=" expr]
relate: "relate" (relation_call | expr) ["in" NAME]
```

## Not proposed

- Free values of type `int`, `bool` or `enum`: no search over structure.
- Optimisation targets ("smallest blank"). A relation holds or does not.

## Compatibility

The six words are already reserved (8.4), so no 0.3 program changes. A processor below
Level 3 rejects `free` and `relate` with E100.

## Open questions

1. Is "nearest the starting values" enough to make two processors agree to within the
   tolerance, or must the solving method be fixed?
2. Should `mate` be defined on joins by name (`relate holds(seam)`) instead of on
   operands?
