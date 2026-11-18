# Proposal 0012: Normative exchange mappings (target: 0.4)

Status: proposed.

## Motivation

Chapter 13 maps ODL kinds to the processing steps of ISO 19593-1, to CFF2 line types and
to DXF layers. It is informative: it was compiled from public descriptions and has not
been checked against the standards. Two exporters may therefore write the same crease
differently, and a die maker cannot rely on an ODL-derived file without checking each
tool. Exchange is where a new format is judged first.

## Proposed change

1. **Confirm** every row of 13.2 and 13.3 against the standard texts, and record the
   clause each row rests on.
2. **Make 13.1, 13.2 and 13.5 normative.** An exporter that claims to write PDF with
   processing steps from ODL MUST use the mapping. 13.3 (CFF2) becomes normative when it
   is confirmed against the format specification; 13.4 (DXF) stays a recommended layer
   scheme, since DXF has no standard for die lines.
3. **Complete the table.** Every kind of chapter 6 gets a row for every target, or the
   explicit entry "no equivalent", with the rule of 13.5 for what the exporter does then.
4. **State direction of loss.** For each target, a table of what cannot be written
   (parameters, panels, hinges, joins, foldings) and what an importer cannot recover.
5. **Import mapping.** The reverse table for an importer to Level 0: which processing
   step, CFF2 type or layer becomes which kind, and which become custom kinds (6.5).
6. **Units and precision.** The unit and number of decimals an exporter writes per
   target, and how arcs and Bézier segments are written where the target has no curve type.

New diagnostics:

| Code | Raised when |
|---|---|
| W500 | An export target has no equivalent for a kind; the line was written as stated in 13.5. |
| W501 | An import found a line type with no ODL kind; it became a custom kind. |

## Not proposed

- New exchange formats.
- Sheet layout in any target. It is outside the language.

## Compatibility

Programs are unchanged. Exporters written against the informative chapter may need to
change the rows that the confirmation corrects.

## Open questions

1. Who confirms against the standard texts, which are not freely available?
2. Should the mapping live in a machine-readable file beside the schema, with the
   chapter generated from it?
