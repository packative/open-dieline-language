---
description: "Files, imports, designs, metadata, drawing settings, pieces, name scopes and indexed names."
---

# 2. Program structure

## 2.1 Files

```
file      = "odl" version { import } { design | component }
import    = "import" STRING "as" NAME
```

A file holds any number of designs and components. `import "closures.odl" as closures`
makes the components of another file available as `closures.<name>`. The path is relative
to the importing file. Imports MUST NOT form a cycle. Only components are imported;
designs of the imported file are ignored.

## 2.2 Designs

```
design = "design" NAME [ STRING ] "{" { design-item } "}"
```

A design is one package: its parameters, materials, pieces, process and foldings. The
optional string is its title. Items may appear in any order, but a name MUST be declared
before it is used (2.5).

```odl
design rsc "Regular slotted container" {
  meta { standard: "FEFCO 0201" }
  param L: length = 300mm in 80mm..1200mm "Inner length"
  material board = corrugated { flute: "B"  caliper: 3mm }
  panel front: wall = rect(L, 150mm)
  folding erect { base: front }
}
```

| Item | Count | Chapter |
|---|---|---|
| `meta { ... }` | 0..1 | 2.3 |
| `drawing { ... }` | 0..1 | 2.4 |
| `param` | any | 3 |
| `let`, `require`, `check` | any | 3, 8 |
| `material` | any | 4 |
| `piece` | any | 5 |
| geometry statements outside a piece | any | 5, 7 |
| `process { ... }` | 0..1 | 10 |
| `folding` | any | 9 |

## 2.3 Metadata

`meta` holds descriptive attributes that do not change geometry. Defined keys:

| Key | Value | Meaning |
|---|---|---|
| `standard` | string | A catalogue code this design follows, e.g. `"FEFCO 0201"`. |
| `description` | string | One sentence about the design. |
| `author`, `license` | string | Provenance. |
| `tags` | list of strings | Free classification. |

Other keys are allowed and are passed through to the resolved dieline unchanged.

## 2.4 Drawing settings

| Key | Values | Default | Meaning |
|---|---|---|---|
| `drawn_side` | `inside`, `outside` | `inside` | The face of the board that faces the viewer in the flat drawing. |
| `precision` | length | `0.001mm` | Coordinates of the resolved dieline are rounded to this step. |
| `tolerance` | length | `0.01mm` | Two points closer than this are the same point (5.10). |

`drawn_side` matters to exporters (a die is usually drawn from the inside, print from the
outside) and fixes the direction of positive fold angles (9.3).

## 2.5 Pieces

```
piece = "piece" NAME [ STRING ] [ "of" NAME ] "{" { geometry-statement } "}"
```

A piece is one blank. `of` names its material; without it the piece uses the only
material of the design, or none if the design declares none. With two or more materials
`of` is required.

Geometry statements written directly in the design body belong to an implicit piece named
`blank`. A design MUST NOT mix an implicit piece with explicit `piece` blocks.

Each piece has its own coordinate frame (5.1). Pieces do not share geometry; they meet
only in a folding (9.5).

## 2.6 Names and scopes

- A design has one namespace for parameters, `let` values, materials, pieces, panels,
  hinges, drawn lines, component instances and foldings. Every name is declared once.
- Panels are design-wide names even when declared inside a piece, so a folding can name
  any panel without qualification.
- A name is visible from the end of its declaration to the end of the design.
- A `for` variable is visible in the loop body only. A `let` inside a `for`, `if` or
  component body is visible to the end of that body.
- A name declared inside an `if` branch exists only when the branch is taken. Using it
  when it does not exist is an error.
- A component body sees its own parameters and declarations only, never the names of the
  design that uses it (7.4).

## 2.7 Indexed names

A declaration inside a loop may carry an index: `draw cut vent[i] ...`. The index is an
integer, or a declared entity when the loop runs over a list of entities (7.2):
`panel top[w] ...` with `w` a panel gives `top[front]`, `top[right]`, ... Each is a
separate entity. The bare name (`vent`, `top`) is the list of all of them, in the order
they were declared.
