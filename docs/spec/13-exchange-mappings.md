---
description: "Informative mapping of ODL line kinds and classes to PDF processing steps (ISO 19593-1), CFF2 line types and DXF layers, and what an exporter must report as lost."
---

# 13. Exchange mappings (informative)

ODL is the design description. Die makers, converters and artwork tools exchange other
formats. This chapter says how the kinds and classes of ODL correspond to them, so that
exporters and importers written by different people agree.

This chapter is informative in this draft. The tables were compiled from public descriptions of
the formats, not from the standards' texts, and MUST be confirmed against ISO 19593-1
and the CFF2 and DDES specifications before they become normative.

## 13.1 What an exporter writes

From a resolved dieline an exporter writes, each once (11.2):

- the free outline segments of every panel, with their kind;
- every hinge, with its kind;
- every drawn line, with its kind and class;
- texts, where the target format has text;
- bridges and nicks, as gaps or as the target's own bridge data.

Dashed kinds are written as the target's own dashed line type where it has one, and
otherwise expanded into individual cuts by the layout rule of 6.1.

The drawing is written as seen from `drawn_side`. A format that expects the other side
gets the drawing mirrored about the y axis, with `inside` and `outside` arguments
unchanged.

## 13.2 PDF processing steps (ISO 19593-1)

| ODL | Processing step |
|---|---|
| `cut` | Cutting |
| `crease(side: outside)`, `score(side: outside)` | Creasing |
| `crease(side: inside)`, `score(side: inside)` | ReverseCreasing |
| `half_cut(side: outside)` | PartialCutting |
| `half_cut(side: inside)` | ReversePartialCutting |
| `perf_crease(side: outside)` | CuttingCreasing |
| `perf_crease(side: inside)` | ReverseCuttingCreasing |
| `emboss` | Embossing |
| `braille` | Braille |
| `foil(method: hot)` | FoilStamping |
| `foil(method: cold)` | ColdFoilStamping |
| `drill` | Drilling |
| `glue_area` | Gluing |
| `bleed` | Bleed |
| `varnish_free` | The inverse of the varnish group: the area the varnish leaves out |
| `text`, `annotation` | Legend |
| `dimension` | Dimensions |

No confirmed counterpart: `perf` (written as Cutting after expansion into individual
cuts), `kiss_cut`, `safety`, `registration`, `construction`.

Processing steps with no ODL kind in this draft: Drilling, FoilStamping, ColdFoilStamping,
Braille, Positions, White. An importer keeps them as custom kinds (6.5).

## 13.3 CFF2 line types

CFF2 numbers its line types, and sites commonly remap them. The usual assignment:

| ODL | CFF2 type |
|---|---|
| `cut` | 1, cut |
| `crease` | 2, crease |
| `perf` | 3, perforation |
| `score`, `half_cut` | 4, score |
| `perf(pattern: zipper)` | 41, zipper |
| `perf_crease` | 42, cut-crease |
| annotation and print classes | auxiliary lines |

CFF2 carries, per line, a rule thickness and bridges as a count and a width. They map to
the `rule`, `bridges` and `bridge_width` arguments (6.1). CFF2 has lines and arcs only: a
Bézier segment is written as arcs fitted within the drawing `tolerance`.

## 13.4 DXF

DXF has no line-type semantics. An exporter writes one layer per kind, named after the
kind (`CUT`, `CREASE`, `SCORE`, `PERF`, `PERF_CREASE`, `HALF_CUT`, `KISS_CUT`, `EMBOSS`,
and the print and annotation kinds in upper case), with reverse variants suffixed
`_REVERSE`. An importer reads layers by a mapping table supplied with the file; ODL
defines no meaning for layer names or colours of other systems.

## 13.5 Reporting loss

An exporter MUST report every entity it could not write faithfully: a kind with no
counterpart, an argument dropped, a curve approximated. An importer MUST keep what it
does not understand as a custom kind or an extension attribute, not drop it.
