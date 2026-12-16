# Proposal 0011 · Text placement and dimension precision

Accepted for 0.6. The specification in chapters 7, 11 and 12 governs the result.

## Motivation

A glue flap is 8 mm wide. A note 3 mm high runs along it. Its capital letters
should sit equally far from the two creases, even if the flap turns through
90 degrees. In 0.5, `anchor` centres the note along its reading direction.
The tool chooses where the letters sit across the flap.

On the same drawing, a designer wants a 25.4 mm tab marked `1.00 in`.
A literal label works until the tab changes size. A label generated from
the measurement should follow the new size and keep its two decimal places.

## Example

Today a tool chooses the vertical position and the number format.

```odl
odl 0.5
design tab {
  param W: length = 25.4mm
  panel flap = rect(8mm, W)
  text note = "GLUE" at (4mm, W / 2) rotate 90deg { height: 3mm, anchor: center }
  dimension span = (0mm, 0mm) to (0mm, W) { offset: 5mm }
}
```

With this proposal, replace the two annotations with the following statements.

```odl
text note = "GLUE" at (4mm, W / 2) rotate 90deg {
  height: 3mm, anchor: center, valign: middle
}
dimension span = (0mm, 0mm) to (0mm, W) {
  offset: 5mm, unit: "in", decimals: 2
}
```

At `W = 38.1mm` the label reads `1.50 in`. The note stays centred at
`(4mm, 19.05mm)`. The tab still measures 38.1 mm in the resolved geometry.

## Proposed changes

### Text (7.2)

Add an optional `valign` attribute. Use the capital height specified by
`height`. In the text's own frame, the baseline is at zero and the top of
a capital letter is at `height`. Descenders and accents do not move the anchor.

| Value | Height placed at the given point |
|---|---|
| `bottom` | Baseline |
| `middle` | Half the capital height above the baseline |
| `top` | One capital height above the baseline |

Apply `anchor` and `valign` in that frame before rotating, mirroring or
placing the text on a panel. Both coordinates of the chosen anchor MUST
map to the placement point. Omission preserves the tool's existing vertical
placement. Treat these three words as fixed values under 2.6.

### Dimensions (7.2)

Add two independent optional attributes for automatically measured labels.

| Key | Type | Meaning |
|---|---|---|
| `decimals` | integer from 0 to 9 | Exact number of digits after the decimal point |
| `unit` | string | One of `"mm"`, `"cm"`, `"m"`, `"in"` or `"pt"` as defined in 1.3 |

Use a string so that the reserved word `in` needs no special grammar rule.
Bound the digit count to keep formatting costs predictable. The upper bound
allows submillimetre detail even when the label is in metres.

1. Measure from the resolved endpoints with the existing `along` rule.
2. Convert the distance to the requested unit, or use millimetres when only
   `decimals` is given.
3. When `decimals` is present, round once to the nearest multiple of
   10 to the power of minus `decimals`. Round exact halves up. Use a decimal
   point, keep trailing zeros and omit the point for zero decimal places.
   Otherwise the tool chooses the number format.
4. An explicit `unit` adds a space and that unit to the number. With
   `decimals` alone, show only the number. With neither attribute the
   tool continues to choose the presentation.

An explicit `label` supplies the complete text. It MUST take precedence over
both settings, including for a translated label. Validate the settings even
when a label is present. Formatting never changes a measurement, a parameter,
a drawing tolerance or a coordinate.

### Resolution and diagnostics (11 and 12)

Preserve explicit settings as optional fields of the corresponding resolved
text or dimension. Use a string for `valign` and `unit` and an integer for
`decimals`. Omit absent fields. Preserve the measurement endpoints and any
explicit label. Do not write an automatically formatted number as a literal
label. This keeps the measurement live across a solved-profile round trip.

Update the resolved schema to constrain these fields. Use E203 for invalid
types, alignment words or units, and E210 for a digit count outside the
domain. No new diagnostic or grammar production is needed. The existing
attribute block already admits all three keys.

## Compatibility and checks

Existing 0.5 files keep their rendering choices. Extension attributes such as
`x_valign` remain extensions. Older processors may ignore the new attributes,
so authors who depend on these settings should use the version that adopts
this proposal.

The specification change should include the reference processor, schema,
editor preview, drawing export, agent guide and a round-trip example. Check
all three vertical positions on rotated and mirrored text. Include `12.5mm`
at zero decimals (`13`), `25.4mm` in inches at two decimals (`1.00 in`),
an explicit label, an omitted format, a wrong unit and both digit limits.
For each case compare the underlying geometry with the unformatted drawing.
