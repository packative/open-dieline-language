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
makes the components and designs of another file available as `closures.<name>`. The
path is relative to the importing file. Imports MUST NOT form a cycle, and an import that
cannot be read is an error (E102). A processor MUST NOT read an import from outside the
directory tree it was told to work in, and SHOULD limit the number and size of imported
files.

An imported design may be used like a free component (7.5): a catalogue item and the
part that other designs reuse are then one text. A design is used only when it is
called; a file that imports another for its components is not affected by the designs
in it. A design of the same file is not a component.

## 2.2 Designs

```
design = "design" NAME [ string ] "{" { design-item } "}"
```

A design is one package: its parameters, materials, pieces, process and foldings.
`meta`, `drawing` and `process` are read before the rest of the body, wherever they
stand; their values may use literals and parameters only. The
optional string is its title. Items may appear in any order, but a name MUST be declared
before it is used (2.6).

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
| `param`, `output`, `table` | any | 3 |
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
| `scheme`, `code`, `edition` | string | The same in parts: `"FEFCO"`, `"0201"`, the edition of the catalogue. |
| `dimensions` | `inner`, `outer`, `crease` | What the main parameters measure: the inside of the package, its outside, or crease to crease on the blank. |
| `joint` | `glued`, `stitched`, `taped`, `none` | How the manufacturer's joint is closed. |
| `description` | string | One sentence about the design. |
| `author`, `license`, `revision` | string | Provenance. |
| `tags` | list of strings | Free classification. |

Other keys are allowed and are passed through to the resolved dieline unchanged.

**Extension attributes.** In any attribute block of any statement, a key that starts
with `x_` is an extension attribute. A processor that does not know it MUST keep it and
write it to the resolved dieline and to the solved profile unchanged. This is how a tool
carries its own data through ODL.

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
piece = "piece" NAME [ string ] [ "of" NAME ] "{" { geometry-statement | NAME ":" value } "}"
```

A piece is one blank. `of` names its material; without it the piece uses the only
material of the design, or none if the design declares none. With two or more materials
`of` is required (E204). The implicit piece cannot state `of`, so a design with several
materials uses `piece` blocks.

Geometry statements written directly in the design body belong to an implicit piece named
`blank`. A design MUST NOT mix an implicit piece with explicit `piece` blocks (E205);
`let`, `require`, `check`, `output` and `table` at design level belong to no piece and
may stand beside `piece` blocks.

A `wrap` is a piece whose panels are derived from another piece (5.12). Wherever this
chapter says piece, a wrap is meant too.

**Conditional pieces.** A `piece` may stand in an `if` block (7.4) that stands directly
in the design, or in such a block nested in another:

```odl
if with_lid {
  piece lid {
    panel top = rect(L + 2mm, W + 2mm)
  }
}
```

- The condition may use parameters and design-level `let` values only.
- A block that holds a piece holds pieces and nested blocks only (E205). A piece in a
  block inside a piece, a group, a loop or a component is E205.
- A piece in a block exists only when the block is taken. A fit, a join or an `output`
  that names it stands under the same condition (9, `if` in a folding); a reference to
  it when it does not exist is E200.
- A design that declares a piece or a wrap MUST resolve to at least one piece (E204).

Attributes of a piece, written in its body:

| Key | Type | Default | Meaning |
|---|---|---|---|
| `count` | int | 1 | The design holds this many identical blanks of the piece. In a folding the blanks are `name[0]`, `name[1]`, ..., and so are their panels and hinges (9.7). |
| `grain_axis` | `x`, `y`, `any` | the material's `grain` | The axis of this piece that must lie along the grain of the board, when it differs from the material's `grain` (4.2); `any` when the piece may be laid either way. A layout tool needs this to know which turns of the blank are allowed. |

Each piece has its own coordinate frame (5.1). Pieces do not share geometry; they meet
only in a folding (9.7).

## 2.6 Names and scopes

There are three kinds of name.

1. **Entities.** A design has one namespace for parameters, `let` values, materials,
   pieces, panels, drawn lines, texts, dimensions, tables, outputs, groups, component
   instances and foldings. Every name is declared once (E200). `panel`, `split` and
   `merge` (5.13) declare panels.
2. **Hinges.** Hinges have their own namespace. A hinge made by attaching a panel has
   the name of that panel, and the two do not clash: `right` is a panel wherever a panel
   or an expression is expected, and a hinge where a hinge is expected (a `fold`, the
   operand of a hinge property such as `.kind`, `.curved`, `.chord` or `.length`, 5.6).
3. **Words.** Roles, line kinds, join types, fit relations and enumerated values have a
   fixed meaning in their position and are not declared. They never clash with an entity:
   a panel may be named `tuck` and have the role `tuck`.

**Bare names.** Three cases, in this order:

1. Where the language itself defines the position as taking one of a fixed set of words
   (a role, a line kind, a join type, a fit relation; attributes and arguments such as
   `role`, `grain`, `side`, `method`, `pattern`, `anchor`, `valign`, `along`), the bare name is that word, whatever
   is declared. `role: width` is the role even in a design with a parameter `width`.
2. Otherwise, a bare name that is declared is an entity.
3. Otherwise, it is read as a word where a value of a user-declared enumeration is
   expected: as the default or override of an `enum` parameter, as an operand of `==`
   or `!=` with a value of an `enum` type or with a value that is itself a word (an
   attribute of a material, the kind of a hinge), as the key in the index of a table
   (3.8), and as the value of an extension attribute or of an unknown metadata key. Anywhere else
   an undeclared name is an error (E200).

Because of case 2, a program SHOULD NOT declare an entity with the name of a value of
one of its own enumerations.

**Groups.** A `group` (5.11) is a namespace of its own. Inside it, its names are used
bare; outside, as `<group>.<name>`. Two groups may declare the same name. A hinge made by
attaching a panel inside a group is named like that panel, qualified the same way.

Scopes:

- Panels are design-wide names even when declared inside a piece, so a folding can name
  any panel without qualification.
- A name MUST be declared earlier in the text than every use of it (E200). This also
  holds for `check`, which is evaluated late (8.3) but may only name what is declared
  before it.
- A `for` variable is visible in the loop body only. A `let` inside a `for`, `if` or
  component body is visible to the end of that body.
- A name declared inside an `if` branch exists only when the branch is taken. Using it
  when it does not exist is an error (E200), except in a folding (7.4).
- After a `split` or a `merge`, the panels it took stop being panels. A later reference
  to one of them as a panel is E200. Their hinges keep their names in the namespace of
  hinges.
- A component body sees its own parameters and declarations only, never the names of the
  design that uses it (7.5).

## 2.7 Indexed names

A declaration may carry an index: `draw cut vent[i] ...`. The index is an integer, or a
declared entity when a loop runs over a list of entities (7.3): `panel top[w] ...` with
`w` a panel gives `top[front]`, `top[right]`, ... Each is a separate entity, identified
by its index value, not by its position: after `for i in 1..3`, `vent[1]` is the entity
declared when `i` was 1.

The bare name (`vent`, `top`) is the list of all of them, in the order they were
declared. It is an empty list when the loop made no pass. An indexed name may also be
declared outside a loop.

A declaration may carry a qualified name (`panel top.lid = ...`). The solved profile
uses this to keep the names of component instances (11.5). The prefix MUST NOT be the
name of a declared entity (E200).

## 2.8 Text in several languages

Wherever a string is a title, a label, a description or a message, it may carry
translations:

```odl
param L: length = 300mm in 80mm..1200mm "Inner length" [ko: "내측 길이", ja: "内寸長さ"]
```

The string itself is the base text. The bracket maps language tags to texts. A tag is a
name: a language code such as `ko`, `ja`, `de`, or a code with a region or script joined
by an underscore (`pt_BR`, `zh_Hant`). A tool shows the text of the user's language and
falls back to the base text. Translations never change evaluation.

This applies to the titles of designs, pieces and foldings, the labels of parameters,
outputs, enumerated values and steps, the messages of `require` and `check`, the string
of a `text`, the `label` of a `dimension`, the `group` of a parameter, and string values
in `meta`. A tag that is not a plain name is written as a string: `"pt-BR": "..."`.
