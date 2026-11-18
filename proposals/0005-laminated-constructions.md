# Proposal 0005: Laminated constructions: turn-ins and wrapped edges (target: 0.4)

Status: proposed.

## Motivation

A rigid box is greyboard covered with a printed wrap. The wrap is larger than the board
by a turn-in on every free edge, and its corners are cut so the turn-ins do not overlap.
In 0.3 the wrap is a second piece drawn by hand and placed with `fit wrap laminated_onto
board` (9.7). Its size repeats the board's size plus allowances, and nothing ties the
two together: change the board and the wrap is wrong without an error.

## Proposed additions

### 1. `wrap`: a piece derived from another piece

```text
piece board of greyboard { ... }

wrap cover of art_paper on board {
  face: outside
  turn_in: 15mm
  corner: mitre          # mitre | square | library
  corner_gap: 1.5 * board.caliper
  edges: all             # or a list: [base.top, base.bottom]
}
```

`wrap NAME of MATERIAL on PIECE` declares a piece whose outline is derived:

- Its panels are the panels of the covered piece that lie on the stated `face`, with the
  same names and hinges. A hinge of the wrap is `score` unless `hinge_kind` says otherwise.
- Every free edge listed in `edges` gets a **turn-in** panel of depth `turn_in`, attached
  by a hinge on that edge, named `<panel>.<edge>.turn_in`, of role `turn_in`.
- At a convex corner between two turn-ins the corner is cut by the `corner` rule:
  `mitre` cuts both at 45° leaving `corner_gap` between them; `square` removes the
  square; `library` leaves a corner that folds over the board corner (the tip is offset
  by `corner_gap`).
- Each wrap hinge is moved outward by half the caliper of the covered board per fold
  between it and the base, so the wrap reaches round the board. This is the one place
  where a derived outline uses `caliper`; the reference model stays without thickness.
- The wrap is fitted `laminated_onto` the covered piece without a `fit` statement.

Statements inside the `wrap` block after the attributes are ordinary geometry
statements on the derived piece: windows, thumb cuts, text.

### 2. Turn-ins in a folding

A folding of the covered piece folds the wrap with it. `fold all to defaults` gives
turn-ins 180°. A turn-in MAY be named in a `fold` like any panel.

### Codes

| Code | Raised when |
|---|---|
| E314 | A `wrap` names an edge that is not a free edge of the covered piece, or two turn-ins overlap after the corner rule. |
| W314 | A turn-in is deeper than the panel it folds onto. |

Grammar sketch:

```text
?design_item: … | wrap
wrap: "wrap" NAME lstring? "of" NAME "on" NAME "{" (attr | geom_stmt)* "}"
```

## Not proposed

- Liners and inner wraps with their own rules (flush cut, short by a margin). A liner is
  still a drawn piece with `laminated_onto`.
- Spine and hinge gaps of book-style cases. They need a construct for several boards
  under one wrap; see the open questions.

## Compatibility

`wrap` and `turn_in` become reserved words. A drawn wrap with `laminated_onto` stays valid.

## Open questions

1. Several boards under one wrap (a case with front, spine and back boards and gaps
   between them): one `wrap ... on [front_board, spine, back_board]` with `gap`, or a
   separate construct?
2. Should the outward shift of wrap hinges be a stated allowance instead of half a caliper?
