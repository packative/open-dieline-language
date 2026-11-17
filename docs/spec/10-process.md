---
description: "The process block: cutting method, rule and crease defaults, nicks, tolerance, bleed, safety and print face."
---

# 10. Process

`process` states how the blank is made. It does not change the geometry a program
describes; it supplies defaults for tooling and limits for checks.

```odl
process {
  method: flatbed_diecut
  tolerance: 0.5mm
  nicks: auto
}
```

| Key | Type | Default | Meaning |
|---|---|---|---|
| `method` | `flatbed_diecut`, `rotary_diecut`, `digital_cut`, `laser` | none | How the blank is cut. |
| `rule` | length | none | Thickness of the steel rule, in mm. A line may override it (6.1). |
| `crease_width` | length | none | Default width of the creasing rule (6.1). |
| `kerf` | length | 0 | Width of material removed by the cut (laser, milling). |
| `tolerance` | length | none | Dimensional tolerance of the finished blank. |
| `nicks` | `auto`, `manual`, `none` | `manual` | `auto`: the processor or the die maker places nicks; `manual`: only `nick` statements; `none`: no nicks, `nick` statements are an error (E205). |
| `nick_width` | length | none | Width of a nick or bridge that does not state its own (6.4). |
| `min_cut_crease_gap` | length | none | If set, an implicit check `min_gap(cut, crease) >= value` on every piece. |
| `bleed` | length | none | Print bleed beyond the cut outline. |
| `safety` | length | none | Distance print content keeps from cuts and creases. |
| `print_face` | `outside`, `inside`, `both`, `none` | `outside` | Printed face of the board. |

Other keys are passed through to the resolved dieline unchanged.

A program is the designed shape. Compensation for tooling (kerf, rule bevel) is applied
by the processor that writes manufacturing files, never by editing the program.
