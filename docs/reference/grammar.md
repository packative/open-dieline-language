---
description: "The normative LALR(1) grammar of ODL 0.6 in Lark syntax, with notes on how to load it and what it does not check."
---

# Grammar

The file `grammar/odl.lark` is normative for syntax. It is an LALR(1) grammar in
[Lark](https://github.com/lark-parser/lark) notation. White space and line breaks are
insignificant; `#` starts a comment.

The [syntax checker](syntax-checker.md) loads it for you:

```python
import odl_lang

tree = odl_lang.parse(open("examples/00-sleeve.odl").read())
```

To load it yourself, use the basic lexer, so that reserved words are reserved everywhere:
`Lark(text, parser="lalr", lexer="basic", maybe_placeholders=False)`.

The grammar checks form only. Names, types, units, selectors and geometry are checked by
a processor, with the codes in [Diagnostics](../spec/12-diagnostics.md).

The raw file is published at `grammar/odl.lark` on this site.

```text
--8<-- "grammar/odl.lark"
```
