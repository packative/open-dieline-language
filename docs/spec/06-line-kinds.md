---
description: "The tooling line kinds (cut, crease, score, perf, perf_crease, half_cut, kiss_cut, emboss) with their arguments, custom kinds, print and annotation kinds, bridges and nicks."
---

# 6. Line kinds

Every line of a dieline has a kind: the operation the tooling performs along it. A kind
is written as a word, optionally with arguments: `crease`, `perf(cut: 3mm, tie: 1mm)`.
A kind is a word, not a declared name (2.6).

## 6.1 Tooling kinds

| Kind | Operation | Through the board | Can be a hinge |
|---|---|---|---|
| `cut` | The knife cuts through the board. | yes | no |
| `crease` | A creasing rule presses the board into a channel so that it folds there. | no | yes |
| `score` | A rule presses or crushes the board along the line without a channel, as on corrugated board. | no | yes |
| `perf` | Perforation: cuts through the board alternating with uncut ties. | in part | yes |
| `perf_crease` | Cut-crease: cuts through the board alternating with creased lengths. | in part | yes |
| `half_cut` | The knife cuts part of the way through the board, from one face. | no | yes |
| `kiss_cut` | The knife cuts through the top layer of a laminate and leaves the carrier whole. | no | no |
| `emboss` | The board is raised or sunk inside a closed outline. | no | no |
| `braille` | Braille dots are embossed inside a closed outline. The dots are artwork; ODL states the area and the tool side. | no | no |
| `drill` | A drill removes a round hole. The hole is made by drilling, not by the die. | yes | no |

Arguments of each kind:

| Kind | Argument | Type | Default | Meaning |
|---|---|---|---|---|
| `crease`, `score` | `side` | `inside`, `outside` | `outside` | The face the rule enters. |
| `crease` | `width` | length | by process | Width of the creasing rule. |
| `perf` | `cut`, `tie` | length | process value | Length of each cut and of each tie between cuts. Required when the process gives none (E204). |
| `perf` | `pattern` | `straight`, `zipper` | `straight` | `zipper`: each cut is angled to the line, the pattern of tear strips. |
| `perf` | `angle` | angle | `45deg` | For `zipper`: angle of each cut to the line. |
| `perf` | `direction` | `forward`, `backward` | `forward` | For `zipper`: the way the teeth lean along the line, which is the direction it tears. |
| `perf_crease` | `cut`, `crease` | length | process value | Length of each cut and of each creased length. Required when the process gives none (E204). |
| `perf_crease` | `side` | `inside`, `outside` | `outside` | The face the creasing rule enters. |
| `half_cut`, `kiss_cut` | `side` | `inside`, `outside` | `outside` | The face the knife enters. |
| `half_cut` | `depth` | number | `50%` | Cut depth as a fraction of the caliper, more than 0 and less than 1. |
| `emboss` | `side` | `inside`, `outside` | `outside` | The face that is raised. |
| `emboss` | `height` | length | none | Height of the relief. |
| `braille` | `side` | `inside`, `outside` | `inside` | The face the embossing tool enters. With `inside`, the dots are read on the outside. |
| `braille` | `height` | length | none | Height of the dots. |

Arguments every tooling kind accepts:

| Argument | Type | Meaning |
|---|---|---|
| `rule` | length | Thickness of the steel rule for this line. Overrides the process value (chapter 10). |
| `tool` | string | Identifier of the tool or rule type in the maker's own system. |
| `bridges` | int | On `cut`: number of bridges, spaced evenly along the line (6.4). |
| `bridge_width` | length | Width of each bridge. |

**Fold direction.** A hinge folds away from the face its tool enters. With the default
`side: outside`, the rule or knife enters the outside face and the panels fold toward
the inside (positive angles, 9.3): for a crease the bead forms on the inside of the
corner, for a half cut the cut opens on the outside. A reverse crease is
`crease(side: inside)`.

**Layout of a dashed kind.** A dashed kind (`perf`, `perf_crease`) starts and ends with
a tie or a creased length, so it never cuts into the line it meets. A processor that
expands the pattern into individual cuts MUST lay it out as follows, so that every
processor produces the same cuts:

1. The pattern is laid out separately on each **run**: the part of the line between two
   consecutive points where it ends or meets another tooling line. A closed line that
   meets no other line is one run, starting at the first point of its path.
2. With run length `r`, cut length `c` and gap length `g` (the tie or the creased
   length), the number of cuts is `n = floor((r - g) / (c + g))`, and at least 0.
3. The `n` cuts are spaced `g` apart and the group is centred on the run. The two end
   gaps are equal and at least `g` long.
4. A run with `n = 0` has no cut: it is a tie, or a plain crease for `perf_crease`.
5. Lengths are measured along the line, also on a curve.
6. For `pattern: zipper`, each cut of length `c` is turned by `angle` about its own
   middle point: counter-clockwise from the direction of the line for `forward`,
   clockwise for `backward`.

## 6.2 Where kinds appear

| Position | Allowed kinds | Default |
|---|---|---|
| A free segment of a panel outline | any tooling kind that is not closed-only | `cut` |
| A hinge (`on ... as`, `hinge ... as`, `split ... as`) | every kind that can be a hinge (E231 otherwise) | `crease` |
| `draw` (7.1) | any kind | none; the kind is required |

`emboss`, `braille` and `foil` are drawn as closed shapes only, and `drill` as a circle
only (E231 otherwise). `braille` and `foil` do not cut: they change no outline and make
no hole. A `drill` circle removes material like a closed `cut` shape: it makes a hole in
the panel, and a hinge MUST NOT pass through it (E304).

```odl
draw foil(method: hot) logo_area in front = rect(40mm, 12mm, origin: center) at front.center
draw braille name_area in front = rect(50mm, 14mm) at (10mm, 8mm)
draw drill hang_hole in header = circle(6mm) at header.center
```

**`untooled`.** An outline segment or a part of a shared boundary may have the kind
`untooled`: no tool works there. On a free outline segment it means the board is not
separated along it, for example where a drawing shows only part of a larger blank. It
takes no arguments, is not a hinge, is of class `annotation`, and is never written to a
manufacturing file.

A free outline segment with a kind other than `cut` leaves the panel attached to the
waste or to a neighbouring blank along it. This is rarely intended; a processor SHOULD
warn (W320).

A line of a hinge-capable kind drawn with `draw` inside a panel is not a hinge. The panel
stays rigid. Typical uses are a tear line (`perf`) and a relief score (`half_cut`). To
make a panel fold along a line, use `split` (5.6).

## 6.3 Print and annotation kinds

These kinds carry information and are never tooled. Each kind belongs to a **class**,
which exporters use to choose a layer.

| Kind | Class | Meaning |
|---|---|---|
| `bleed` | print | Outline of the print bleed area. |
| `safety` | print | Outline of the area that text and marks must stay inside. |
| `glue_area` | print | Area where adhesive is applied. Argument `face`: `inside` or `outside`. |
| `varnish_free` | print | Area kept free of coating, usually under a glue area. Argument `face`. |
| `foil` | print | Area that receives foil. Arguments `method`: `hot` (default) or `cold`; `face`: `inside` or `outside` (default). |
| `registration` | print | A registration mark for print-to-cut alignment. |
| `grain_mark` | print | A drawn symbol for the grain or flute direction. The direction itself is the material's `grain` (4.2). |
| `annotation` | annotation | Any note or outline for people. |
| `construction` | annotation | Helper geometry; not exported to manufacturing files. |

Tooling kinds are of class `tooling`. Text is written with the `text` statement (7.2).

## 6.4 Bridges and nicks

A bridge or nick is a short gap in a cut line that keeps the blank attached to the sheet
until it is stripped.

- **Evenly spaced.** `cut(bridges: 2, bridge_width: 0.5mm)` on an outline segment or a
  drawn line places that many gaps at equal distances along it, none at its ends.
- **At a position.** `nick` places one gap:

    ```odl
    nick front.bottom @ 50% { width: 0.4mm }
    ```

    The operand is a point on a `cut` line (E330 otherwise). `width` MUST be given here
    or as `nick_width` in the process (chapter 10).
- **By the maker.** A process may leave the placing to the processor or die maker
  (`nicks: auto`).

## 6.5 Custom kinds

A processor MUST reject a kind it does not know (E230), with one exception. A kind whose
name starts with `x_` is a custom kind. It is passed through to the resolved dieline
with its arguments, and a processor that does not know it uses its declared class:

```odl
draw x_wave_rule(action: cutting, fold: false, tool: "W12") edge_wave in lid = path {
  move (0mm, 20mm)
  line to (80mm, 20mm)
}
```

| Argument | Values | Default | Meaning |
|---|---|---|---|
| `action` | `cutting`, `partial`, `pressing`, `none` | `none` | What the tool does to the board: cuts through, cuts in part, presses, or nothing. |
| `fold` | bool | `false` | Whether the line can be a hinge. Not with `action: cutting` (E231). |
| `side` | `inside`, `outside` | `outside` | The face the tool enters; fixes the fold direction as in 6.1. |

A custom kind is of class `tooling` (6.3) unless its `action` is `none`, when it is of
class `annotation`. It also takes the arguments every tooling kind accepts.

Custom kinds let an importer keep the special rules of another system (wave, scallop,
stripping and so on) without loss.
