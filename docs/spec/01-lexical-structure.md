---
description: "Source text, names, numbers with units, strings, operators, the reserved words and the version line."
---

# 1. Lexical structure

## 1.1 Source text

An ODL source file is UTF-8 text. The file extension is `.odl`. Spaces, tabs and line
breaks separate tokens and have no other meaning. A `#` outside a string starts a comment
that runs to the end of the line. Text that does not match the grammar is an error (E100).

## 1.2 Names

```
NAME = [A-Za-z_][A-Za-z_0-9]*
```

Names are case-sensitive. By convention names use `snake_case`. A reserved word (1.6)
MUST NOT be used as a name.

## 1.3 Numbers and units

```
NUMBER = digits [ "." digits ] [ unit ]
unit   = "mm" | "cm" | "m" | "in" | "pt" | "deg" | "rad" | "s" | "%"
```

The unit follows the digits with no space (`3mm`, `90deg`, `50%`). There are no negative
literals; `-3mm` is the negation operator applied to `3mm`. There is no exponent form and
no leading-dot form: write `0.5`, not `.5`.

| Unit | Dimension | Value in base unit |
|---|---|---|
| `mm` | length | 1 mm |
| `cm` | length | 10 mm |
| `m` | length | 1000 mm |
| `in` | length | 25.4 mm |
| `pt` | length | 25.4 / 72 mm (the PostScript point) |
| `deg` | angle | 1 degree |
| `rad` | angle | 180 / π degrees |
| `s` | time | 1 second |
| `%` | number | 0.01 |

A number without a unit is a plain number (3.2). The solved profile uses plain numbers
only.

`in` is both a unit and a reserved word. `2in` is two inches; `2 in 1..4`, with a space,
is the number 2 followed by a range. Thicknesses of steel rule are given in mm, not in
rule points, which differ from `pt`.

## 1.4 Strings

A string is enclosed in double quotes and stays on one line. `\"` and `\\` are the only
escapes. Strings are used for titles, descriptions and messages; they are never computed.
A string may carry translations (2.8).

## 1.5 Punctuation and operators

```
{ } ( ) [ ] , : . = ~ @ ..
+ - * /
== != < <= > >=
```

## 1.6 Reserved words

```
about along and arc as at bulge ccw chamfer check close component curve cw design
dimension draw drawing drawn else export false fillet fit fold folding follow for free
from group hinge if import in into join kind large let line material merge meta mirror
mirrored move nick not odl of on or output panel param path piece process radius relate
require reversed rotate split step table text then through to true use via wrap
```

A reserved word MUST NOT be declared as a name (E100). It may be used where no
declaration happens: after a `.` (`h.kind`, `p.piece`), as an attribute key
(`along: x`) and as the name of a named argument (`radius: 3mm`). The eight words that
start or continue an expression are excluded from this: `and`, `or`, `not`, `if`,
`then`, `else`, `true`, `false`.

Type names (`length`, `angle`, ...), shape functions (`rect`, `extend`, ...) and words
(roles, line kinds, join types, fit relations) are not reserved. A program SHOULD NOT
declare an entity with the name of a built-in function. The words `mate`,
`align`, `symmetric` and `clearance` are functions of relations (8.4) and SHOULD NOT be
declared. `all` and `defaults` have a meaning in a folding (9.2) and MUST
NOT be declared (E200).

## 1.7 Version line

Every file starts with the version of the language it is written in:

```odl
odl 0.6
```

A processor MUST reject a file without a version line, or whose major version it does
not support (E101), and SHOULD accept
a file with the same major version and a lower or equal minor version.
