# Proposal 0002: Conditional pieces and conditional path segments (target: 0.4)

Status: accepted into draft 0.4. Where this text differs from the specification, the
specification holds. Difference: a `fillet` or `chamfer` treats the corner at the end of
its segment, as everywhere else in a path, not at its start.

## Motivation

An option of a design often changes its shape, not only a dimension: a closure that is
a tuck or a plain flap, a wall with or without a locking tab, a box sold with or without
its lid. Draft 0.3 lets a geometry statement stand in an `if`, but two things cannot:

| Limit in 0.3 | Effect |
|---|---|
| A `path` is one statement | An option that adds or removes a vertex replaces the whole outline |
| A `piece` cannot stand in an `if` | An option cannot add or remove a blank |

The first is the larger problem. A wall panel names every vertex of its outline, so an
option at its top edge and an option at its bottom edge change the same statement. The
outline must then be written once per combination of the two options: 16 copies for two
independent options of 4 values each. The copies differ in a few segments and repeat the
rest, which is hard to write, to review and to keep correct.

The second has no workaround inside one design. Two designs must be written, one with
the piece and one without, and everything they share is repeated.

## Proposed additions

### 1. `if` and `for` inside a path

A path may hold `if` / `else` blocks and `for` loops whose bodies are path segments.

```text
panel front {
  outline: path {
    move (0mm, 0mm)
    line to (L, 0mm)
    line to (L, H)
    if closure == tuck {
      line to (L - 3mm, H + T)
      line to (3mm, H + T)
    }
    line to (0mm, H)
    close
  }
}
```

Rules:

- A block holds segments only; `move` and `close` stay outside every block.
- The condition follows the rules of a geometry `if` (chapter 4): it may use
  parameters, `let` values and the loop variable, not entity geometry.
- A segment name (`as NAME`) declared in a block exists only when the block is taken.
  A reference to it where the block is not taken is E200.
- In a `for`, a segment name takes the loop index as for other indexed names.
- `fillet` and `chamfer` on a segment apply to the corner at its start point, whichever
  segment precedes it after the blocks are resolved.
- The resolved path must still close without crossing itself (E301).

Grammar sketch:

```text
path: "path" "{" move_to path_item* close? "}"
?path_item: path_seg | path_if | path_for
path_if: "if" expr "{" path_item* "}" ["else" (path_if | "{" path_item* "}")]
path_for: "for" NAME "in" expr [".." expr] "{" path_item* "}"
```

### 2. `if` around a piece

A design may hold `if` / `else` blocks whose bodies are pieces, and the items that
belong to them (`material` bindings by piece, `folding` steps that name the piece).

```text
design two_piece_box "Two-piece box" {
  param with_lid: bool = true
  piece tray { ... }
  if with_lid {
    piece lid { ... }
  }
  folding erect {
    ...
    if with_lid { fit lid slides_into tray }
  }
}
```

Rules:

- The condition may use parameters and design-level `let` values only.
- A piece declared in a block exists only when the block is taken. A reference to it
  where the block is not taken (a fit, a join, an `output`) is E200.
- A design must resolve to at least one piece (E204 otherwise).
- `piece … of NAME` and `count` are unchanged.

Grammar sketch:

```text
?design_item: … | piece | design_if
design_if: "if" expr "{" (piece | design_if)* "}" ["else" (design_if | "{" (piece | design_if)* "}")]
```

## Example: before and after

Today, in ODL 0.3:

```odl
odl 0.3

design carton_wall "Wall with an optional tuck" {
  param L: length = 80mm
  param H: length = 120mm
  param T: length = 15mm
  param closure: enum(plain "Plain", tuck "Tuck") = plain

  # the whole outline is written once per value of the option
  if closure == tuck {
    panel front: wall = path {
      move (0mm, 0mm)
      line to (L, 0mm)
      line to (L, H)
      line to (L - 3mm, H + T)
      line to (3mm, H + T)
      line to (0mm, H)
      close
    }
  } else {
    panel front: wall = path {
      move (0mm, 0mm)
      line to (L, 0mm)
      line to (L, H)
      line to (0mm, H)
      close
    }
  }
}
```

With this proposal:

```text
odl 0.4

design carton_wall "Wall with an optional tuck" {
  param L: length = 80mm
  param H: length = 120mm
  param T: length = 15mm
  param closure: enum(plain "Plain", tuck "Tuck") = plain

  panel front: wall = path {
    move (0mm, 0mm)
    line to (L, 0mm)
    line to (L, H)
    if closure == tuck {
      line to (L - 3mm, H + T)
      line to (3mm, H + T)
    }
    line to (0mm, H)
    close
  }
}
```

The outline is written once. A second option on the bottom edge adds one more block, not a second copy of everything.

## Not proposed

- A conditional single vertex written inline (`line to P if cond`). The block form
  covers it and keeps one way to write a condition.
- Conditional `param` declarations. `show_when` already covers what an editor shows.

## Compatibility

Both additions are new syntax in places that reject it today, so every 0.3 program
keeps its meaning. The solved profile is not affected: it holds no conditions.

## Open questions

1. Should a reference to a conditional segment or piece be checked statically (the
   reference must stand under an implied condition) or only when the design is
   resolved? Static checking finds the error for option values nobody tried.
2. Should the same block form be allowed in `polygon` point lists?
