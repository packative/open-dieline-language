# Proposal 0009: A board without thickness (target: 0.5)

Status: accepted into draft 0.5. Where this text differs from the specification, the
specification holds. The open questions are decided as follows, each by the reasoning of
this proposal:

1. No warning for a `half_cut` on a board of caliper 0. Its depth of 0 is what a drawing
   that ignores the board means, and the kind of the line is kept for the drawing that is
   compensated later.
2. The default folding `tolerance` at a caliper of 0 stays 0.2 mm. The rule "largest
   caliper + 0.2 mm" is unchanged, as the proposed change says; the drawing `tolerance`
   (0.01 mm by default) is far below what a folding of real board needs.

The text is written into 4.2, 4.5, 5.12, 6.1, 9.1 and 12.

## Motivation

A parametric dieline compensates for the board: a wall one caliper shorter so that it
fits inside its neighbour, a slot two calipers wide, a flap that reaches one caliper
further. In ODL these allowances are expressions over `board.caliper` (4.3), and the
system that evaluates a design supplies the caliper of the board it runs (4.5).

An existing template library of about 500 parametric dielines was checked against this.
It has 278 parameters for the board thickness, and 267 of them accept `0`: the library
reads a thickness of 0 as "draw the nominal sizes, ignore the board". A designer uses it
for a first sketch, for a sample cut on a plotter from thin card, and for a drawing that
another department will compensate later. 75 of the templates, once written in ODL, take
the caliper of their material from such a parameter. In ODL the same choice reaches a
design as a supplied `board.caliper` of `0mm` (4.5).

The specification does not say whether `caliper: 0mm` is allowed:

- 4.2 lists `caliper` as a required length with no range.
- 4.5 requires the caliper to be known after binding (E204), and says nothing about its
  value.
- Several defaults are derived from the caliper and become 0 with it: `bend_radius`
  (4.2), the `corner_gap` and `allowance` of a wrap (5.12). The default folding
  `tolerance` is the largest caliper plus 0.2 mm (9.1).
- A processor can read "a function argument outside its domain" (E210) as covering a
  caliper of 0, and refuse the design. Another processor accepts it. The same program
  then evaluates on one and fails on the other.

A negative caliper is not covered either.

## Proposed change

`caliper` is a length of at least `0mm`.

- A caliper below `0mm` is an error (E201), stated in the program or supplied (4.5).
- `0mm` is allowed. It means a board whose thickness the geometry ignores: every
  allowance that is a multiple of the caliper is 0, and the drawing shows the nominal
  sizes.
- The defaults derived from the caliper follow it: with a caliper of 0, `bend_radius`
  is 0, a wrap's `corner_gap` and `allowance` are 0, and the default folding
  `tolerance` is 0.2 mm.
- A `half_cut` on such a board keeps its `depth` as a fraction (6.1); the fraction of 0
  is 0, which is what a drawing that ignores the board means. Nothing else in the
  language divides by the caliper.
- A design that cannot be drawn without a board says so: `require board.caliper > 0mm
  "This design needs the board thickness"`. A division by the caliper in a program is
  E210, as every division by zero is.

No syntax changes.

## Change to the chapters

| Chapter | Change |
|---|---|
| 4.2 Attributes | `caliper`: a length of at least `0mm`; the meaning of `0mm` |
| 4.5 Binding a material | A supplied caliper below `0mm` is E201 |
| 5.12 Wraps, 9.1 Foldings | The defaults derived from the caliper at a caliper of 0 (no change of rule, a sentence each) |
| 12 Diagnostics | E201 also covers a caliper below `0mm` |

## Example: before and after

Today, in ODL 0.4, a tray whose side walls make room for the board:

```odl
odl 0.4

design tray "Open tray" {
  param L: length = 200mm
  param W: length = 120mm
  param H: length = 40mm
  material board = carton { caliper: 0.5mm }

  panel base: base = rect(L, W)
  panel front: wall = extend(H) on base.bottom
  panel back: wall = extend(H) on base.top
  panel left: wall = extend(H - board.caliper) on base.left
  panel right: wall = extend(H - board.caliper) on base.right
}
```

When the system that evaluates it supplies `board.caliper` as `0mm`, the result depends
on the processor: the nominal tray, or E210.

With this proposal the program is unchanged. With a supplied caliper of `0mm` every
processor draws the nominal tray; with `-1mm` every processor reports E201. A design that needs a real
board adds one line:

```text
  require board.caliper > 0mm "This tray needs the board thickness"
```

## What it breaks

Nothing that is valid today on every processor. A processor that refused a caliper of 0
accepts it.

## Not proposed

- **A separate flag for "thickness ignored".** A caliper of 0 already says it, and every
  allowance follows without a condition in the program.
- **A minimum caliper per material label.** Labels have no meaning in the language (4.1).

## Open questions

1. Should a processor warn when a design with a caliper of 0 has a `half_cut`, whose
   depth is then 0?
2. Should the default folding `tolerance` at a caliper of 0 stay 0.2 mm, or become the
   drawing `tolerance`?
