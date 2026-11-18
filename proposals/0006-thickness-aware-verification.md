# Proposal 0006: Thickness-aware verification (target: 0.4)

Status: proposed.

## Motivation

Level 2 verifies joins on a model without thickness (9.4). An error smaller than the
tolerance, about one caliper, passes (9.6). That is exactly the size of the errors that
matter in practice: a tuck that is one board thickness too long, a glue flap on the
wrong side of the wall, an insert that does not go into its tray. A stated join records
which face is inside but nothing measures it.

## Proposed additions

### 1. Level 2T

A new conformance level between 2 and 3. A Level 2T processor does everything of Level
2 and verifies with thickness when a folding asks for it:

```text
folding erect {
  base: front
  thickness: on          # off (default) | on
  ...
}
```

### 2. The thick model

Normative, so that two processors agree:

- A panel is a slab of thickness `caliper` of its material. Its **inside face** is the
  drawn face when `drawn_side` is `inside`. The reference plane of the thin model is the
  face the creasing tool enters for the hinge that carries the panel; for the base panel
  it is the inside face.
- A hinge folded by θ toward the inside behaves as a pivot on the inside face. The two
  slabs stay in contact along the inside edge; on the outside the gap is bridged, and no
  shape is defined for the bridge.
- With `bend_radius` set on the material, the pivot is replaced by an arc of that radius
  on the neutral surface, at `neutral` × caliper from the inside face (`neutral`: a
  number from 0 to 1, default 0.5, new material attribute).

### 3. What is verified

- **Face join.** The two named faces touch: the distance between the faces, not the
  reference planes, is at most `τ_t`, and the slabs do not interpenetrate by more than `τ_t`.
- **Edge join.** As in Level 2, measured between the nearest faces of the two slabs.
- **Slot join.** The slot is at least as wide as the caliper of the tab plus `clearance`,
  and at least as long as the tab section.
- **Fits.** `slides_into` and `inside`: the moving piece, as a set of slabs, clears the
  target by at least `clearance` on every side.
- **Interference.** Two slabs of one piece that interpenetrate by more than `τ_t` in the
  final state are reported (E425), apart from the two panels of a face join.

`τ_t` is the folding attribute `thickness_tolerance`, default 0.1 mm.

### Codes

| Code | Raised when |
|---|---|
| E423 | A face join holds in the thin model but its faces are apart, or the stated faces are on the wrong side. |
| E424 | A slot is narrower than the board that passes through it, or a fit does not clear. |
| E425 | Two panels interpenetrate in the final state. |
| W424 | `thickness: on`, and a material has no `caliper` or the processor is below Level 2T; the folding is verified at Level 2. |

## Not proposed

- A shape for the outside of a fold, crease bulge or delamination.
- Curved creases: a panel behind one still has no position.
- Compression of the board at a crease.

## Compatibility

The default is `thickness: off`: every 0.3 folding verifies as before. Level 2T is
optional; a Level 2 processor ignores `thickness: on` and reports W424.

## Open questions

1. Is a pivot on the inside face the right default for corrugated board, where the
   crease is pressed from the inside and the liner stretches on the outside?
2. Should examples that pass Level 2 today be required to pass Level 2T, with their
   allowances corrected?
