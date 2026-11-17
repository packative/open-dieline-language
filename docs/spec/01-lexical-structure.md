---
description: "Source text, names, numbers with units, strings, operators, the reserved words and the version line."
---

# 1. Lexical structure

## 1.1 Source text

An ODL source file is UTF-8 text. The file extension is `.odl`. Spaces, tabs and line
breaks separate tokens and have no other meaning. A `#` outside a string starts a comment
that runs to the end of the line.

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
literals; `-3mm` is the negation operator applied to `3mm`. There is no exponent form.

| Unit | Dimension | Value in base unit |
|---|---|---|
| `mm` | length | 1 mm |
| `cm` | length | 10 mm |
| `m` | length | 1000 mm |
| `in` | length | 25.4 mm |
| `pt` | length | 25.4 / 72 mm |
| `deg` | angle | 1 degree |
| `rad` | angle | 180 / π degrees |
| `s` | time | 1 second |
| `%` | number | 0.01 |

A number without a unit is a plain number. Where a length is expected, a plain number is
read as millimetres; where an angle is expected, as degrees; where a time is expected, as
seconds (3.2). The solved profile uses plain numbers only.

## 1.4 Strings

A string is enclosed in double quotes and stays on one line. `\"` and `\\` are the only
escapes. Strings are used for titles, descriptions and messages; they are never computed.

## 1.5 Punctuation and operators

```
{ } ( ) [ ] , : . = ~ @ ..
+ - * /
== != < <= > >=
```

## 1.6 Reserved words

```
along and arc as at bulge ccw check close component curve cw design draw drawing else
export false fit fold folding for hinge if import in into join kind large let line
material meta move nick not odl of on or panel param path piece process radius require
rotate split step then to true use via
```

Type names (`length`, `angle`, ...), line kinds (`cut`, `crease`, ...), shape functions
(`rect`, `extend`, ...) and attribute keys are ordinary names with a defined meaning in
their position. They are not reserved, but a program SHOULD NOT declare an entity with
the name of a built-in function or line kind.

## 1.7 Version line

Every file starts with the version of the language it is written in:

```odl
odl 0.1
```

A processor MUST reject a file whose major version it does not support, and SHOULD accept
a file with the same major version and a lower or equal minor version.
