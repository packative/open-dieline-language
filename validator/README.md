# odl-lang: syntax checker for ODL

The Python package `odl_lang` holds the normative grammar of ODL and checks that a text
is syntactically valid. It is the only code this repository ships.

It does not evaluate a program. Whether names are declared, units agree, selectors
resolve or the geometry is well formed is decided by a processor, which is a separate
project.

## Install

```sh
pip install ./validator
```

## Use

```python
import odl_lang

problems = odl_lang.check(open("design.odl").read())
for p in problems:
    print(p.format("design.odl"))        # design.odl:7:12: E100 unexpected `}`

tree = odl_lang.parse(source)             # a Lark tree; raises odl_lang.SyntaxProblem
odl_lang.grammar_path()                   # the grammar file, for other parsers
odl_lang.reserved_words()                 # the reserved words, read from the grammar
```

```sh
odl-lang check examples/*.odl
odl-lang check design.odl --json
```

## What is checked

| Code | Meaning |
|---|---|
| E100 | The text does not match the grammar. This includes a reserved word used as a declared name. |
| E101 | The version line is missing, malformed, or names a version this checker does not read. |

The exit code of `odl-lang check` is 1 when any file has a finding.
