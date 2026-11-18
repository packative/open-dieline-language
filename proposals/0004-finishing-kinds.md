# Proposal 0004: Kinds for braille and drilling (target: 0.4)

Status: accepted into draft 0.4. Where this text differs from the specification, the
specification holds. Differences: `drill` is drawn as a circle only, so the form
`draw drill(diameter: ...) NAME at POINT` and the argument `diameter` do not exist and
the grammar is unchanged. The kind `foil` that this proposal also contained was removed
by proposal 0007 and is no longer described here.

## Motivation

Folding cartons for pharmaceuticals carry braille, and
many blanks carry drilled holes (hang holes, ventilation). In 0.3 these are custom kinds
(`x_braille`, 6.5). Two programs then name the same thing differently, and a check such as
"braille stays 8 mm clear of a crease" cannot be written against a known kind.

## Proposed additions

Two kinds, with the arguments every tooling kind accepts (`tool`) where they apply.

| Kind | Class | Shape | Arguments | Meaning |
|---|---|---|---|---|
| `braille` | tooling | closed | `side` (default `inside`: embossed from the inside, read on the outside); `height`: length | An area of embossed braille dots. The dots are artwork; ODL states the area and the tool side. |
| `drill` | tooling | closed circle, or a point | `diameter`: length when drawn at a point | A hole made by a drill, not by the die. |

```text
draw braille name_area in front = rect(50mm, 14mm) at (10mm, 8mm)
draw drill(diameter: 6mm) hang_hole in header at header.center
```

Rules:

- `braille` on an open line is E231, as for `emboss`.
- `braille` does not cut: it does not change a panel outline and creates no hole.
- `drill` removes material like a `cut` circle: it creates a hole in the panel, and a
  hinge may not pass through it (E304). `drill` on a shape that is not a circle is E231.
- Neither can fold: on a hinge they are E231.
- `min_gap` accepts the two names, so `check min_gap(braille, fold_line) >= 8mm` works.

Grammar: two words are added to the kind names; `drill ... at <point>` uses the
existing placement.

## Example: before and after

Today, in ODL 0.3:

```odl
odl 0.3

design header_card "Header card" {
  param W: length = 90mm
  param H: length = 140mm

  panel card = rect(W, H)

  # custom kinds: every program picks its own names and arguments
  draw x_braille(action: pressing, side: inside) name_area in card = rect(50mm, 14mm) at (20mm, 12mm)
  draw cut hang_hole in card = circle(6mm) at (W / 2, H - 12mm)

  # a rule about braille can only be written against the custom name
  check min_gap(x_braille, cut) >= 5mm "Braille stays clear of the edge"
}
```

With this proposal:

```text
odl 0.4

design header_card "Header card" {
  param W: length = 90mm
  param H: length = 140mm

  panel card = rect(W, H)

  draw braille name_area in card = rect(50mm, 14mm) at (20mm, 12mm)
  draw drill(diameter: 6mm) hang_hole in card at (W / 2, H - 12mm)

  check min_gap(braille, cut) >= 5mm "Braille stays clear of the edge"
}
```

The lines mean the same in every program, and the hole is stated as drilled, not die-cut.

## Not proposed

- Braille text content and dot layout. They belong to the artwork.
- Print and finishing areas: foil, varnish, lamination. They are outside the language.

## Compatibility

`braille` and `drill` become kind names. A 0.3 program that uses one
of them as an entity name is not affected (kinds are in the word namespace, 2.6), but a
custom kind `x_braille` should be rewritten to `braille`.

## Open questions

1. Should `braille` carry the standard it follows (cell spacing) as an argument?
2. Is `drill` at a point enough, or is a `drill` line of holes (a row with a pitch) needed?
