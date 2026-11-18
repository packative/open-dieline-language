# Proposal 0007: Materials bound from outside; print areas out of the language (target: 0.4)

Status: accepted into draft 0.4.

## Motivation

A dieline is a structure: panels, folds, cuts. Two parts of draft 0.3 reach beyond it.

**Print and finishing areas.** The kinds `bleed`, `safety`, `varnish_free` and
`registration`, and the process keys `bleed`, `safety` and `print_face`, describe the
print job, not the blank. A bleed outline is the cut outline grown by a margin; a
safety outline is the same shrunk. Every prepress system derives them itself, with its
own margins per job and per printer. Written into the dieline they are a second copy
that goes stale.

**Board catalogues.** `material board = folding_boxboard { caliper: 0.4mm }` reads as
if the program chose the board. It does not: the same design is made in several boards,
and the board is picked in the system that runs the job. The class list of chapter 4.1
and attributes such as `grammage`, surface and trade name are catalogue data.

What the dieline does depend on is a small set of board **values**: the caliper that
sizes a wall or a slot, the grain direction, the bend radius, the allowances. Those
must stay, and the system that evaluates the design must be able to supply them.

## Change to the grammar

One change: the material of a `wrap` becomes optional.

```text
wrap: "wrap" NAME lstring? ["of" NAME] "on" NAME "{" (geom_stmt | attr)* "}"
```

Kinds and attribute keys are words, not grammar, so removing them changes no rule.

## Change to the chapters

| Chapter | Change |
|---|---|
| 4 Materials | The second name of a material is a free label. 4.1 loses its class list and W401. Catalogue attributes leave the table. New 4.5: binding a material from outside |
| 6.1, 6.3 | `bleed`, `safety`, `varnish_free`, `registration`, `foil`, `emboss`, `braille` and `drill` are removed. The class `print` becomes `marking` and holds `glue_area` and `grain_mark` |
| 10 Process | The keys `bleed`, `safety` and `print_face` are removed |
| 0.3 Scope | Print, finishing and board catalogues are listed as outside the language |
| 5.12 Wraps | `of` is optional |
| 11.1 | Material values are bound before parameters |
| 12, 13 | W401 removed; mapping rows of the removed kinds removed |

Rules of the new section 4.5:

- A processor MUST let its caller supply any attribute of any material of a design,
  addressed as `<material>.<key>`. A supplied value replaces the stated one before
  anything else is evaluated.
- A supplied value has the type of the attribute (E201).
- `caliper` MUST be known after binding, stated or supplied (E204).
- A program SHOULD state the values it was designed with, so that it evaluates alone.

Kept, because they are structure or tooling: `glue_area` (where the blank is glued),
`grain_mark`, `text`, `dimension`, and the tooling keys of
`process` (rule, crease width, nicks, tolerance).

## Examples before and after

Today, in ODL 0.3:

```odl
odl 0.3

design sleeve "Sleeve" {
  param L: length = 90mm
  param W: length = 30mm
  param H: length = 60mm

  # the program names a board grade and carries catalogue data
  material board = folding_boxboard { caliper: 0.4mm  grain: x  grammage: 300  name: "GC1 300" }
  process { bleed: 3mm  safety: 3mm  print_face: outside }
  let t = board.caliper

  panel front: wall = rect(L, H)
  panel right: wall = extend(W) on front.right
  panel back: wall = extend(L) on right.right
  panel left: wall = extend(W - t) on back.right
  panel glue_flap: glue = extend(12mm, taper: 10deg) on front.left

  # print areas drawn by hand, a second copy of the outline
  draw bleed bleed_line = rect(L * 2 + W * 2 + 18mm, H + 6mm) at (-15mm, -3mm)
  draw safety safe_front in front = rect(L - 6mm, H - 6mm) at (3mm, 3mm)
  draw varnish_free no_varnish in glue_flap = rect(12mm, H)
}
```

With this proposal:

```text
odl 0.4

design sleeve "Sleeve" {
  param L: length = 90mm
  param W: length = 30mm
  param H: length = 60mm

  # the values the geometry needs, as defaults; the CAD system supplies the real board
  material board = carton { caliper: 0.4mm  grain: x }
  let t = board.caliper

  panel front: wall = rect(L, H)
  panel right: wall = extend(W) on front.right
  panel back: wall = extend(L) on right.right
  panel left: wall = extend(W - t) on back.right
  panel glue_flap: glue = extend(12mm, taper: 10deg) on front.left

  draw glue_area(face: outside) glue_zone in glue_flap = rect(12mm, H)
}
```

Evaluated with `board.caliper = 0.6mm` supplied from outside, the left wall is 0.6 mm
narrower. Bleed, safety margin and varnish-free area are derived from this outline by
the system that prepares the print.

## What it breaks

- A program that draws `bleed`, `safety`, `varnish_free`, `registration`, `foil`,
  `emboss`, `braille` or `drill` is rejected (E230). It uses a custom kind (`x_bleed`, `x_emboss`) or drops
  the line.
- The process keys `bleed`, `safety` and `print_face` lose their meaning; like any
  unknown key they are passed through unchanged.
- The class of `glue_area` and `grain_mark` in a resolved dieline reads `marking`, not
  `print`.
- A processor that chose `bend_radius` from the material class now chooses it from
  `flute` and `walls`.

## Not proposed

- Removing `material`. Caliper and grain change the geometry.
- Removing `glue_area`. It states where the structure is glued.
- A syntax for declaring a material without values. Stated defaults keep a program
  self-contained.

## Open questions

1. Should the label of a material be dropped from the syntax altogether
   (`material board { caliper: 0.4mm }`)? It would change every existing program.

Settled after acceptance: `emboss`, `braille` and `drill` follow the print kinds out,
and with them proposal 0004, which had added them. They are steps of their own, made
with other tools than the die and placed by the artwork or the job. The rule is now
simple: the language holds the lines the die cuts and creases, and where the blank is
glued. A design that must carry another step uses a custom kind, which `min_gap`
accepts like any other: `check min_gap(x_braille, fold_line) >= 8mm`. A hole is a closed
`cut` shape, as before.
