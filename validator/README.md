# open-dieline-language: syntax checker and reference processor for ODL

The Python package `open-dieline-language` (import name `odl_lang`, command `odl-lang`) holds the normative grammar of ODL. It checks that a text
is syntactically valid, and its reference processor evaluates a design into the resolved
dieline of chapter 11 and writes it as DXF.

## Install

```sh
pip install open-dieline-language     # stable release
pip install ./validator               # from a checkout of the repository
```

## Check the syntax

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

| Code | Meaning |
|---|---|
| E100 | The text does not match the grammar. This includes a reserved word used as a declared name. |
| E101 | The version line is missing, malformed, or names a version this checker does not read. |

The exit code of `odl-lang check` is 1 when any file has a finding.

## Evaluate a design

`resolve` evaluates a design with its parameter values and returns the resolved dieline
in the JSON form of 11.3, which `schema/odl-resolved.schema.json` describes. Errors and
warnings are reported in `diagnostics` with the codes of chapter 12; they are not raised.

```python
result = odl_lang.resolve(source, {"L": "120mm", "window": False})
result["valid"]                           # False when an error or a failed check was found
result["diagnostics"]                     # [{"code": "E201", "severity": "error", "message": ..., "line": 16, "column": 3}]
result["pieces"][0]["panels"]             # outlines, holes, areas
result["design"]["outputs"]               # the values of `output` statements
```

A parameter value is a number (millimetres for lengths, degrees for angles), a string
with a unit (`"120mm"`, `"30deg"`), a boolean or an enum value. `materials` overrides
material values: `resolve(source, materials={"board": {"caliper": 0.5}})`.

A wrong parameter value (E201) is reported and nothing is drawn, but `design.parameters`
still lists every parameter with its default, so an editor can show the fields.

Imports (2.1) are read through `files`: a mapping of workspace paths to texts, or a
function from a path to its text. Paths are relative, use `/` and never leave the
workspace; `path` is the main file's own path in it. A diagnostic in an imported file
names it in `file`.

```python
files = {"parts/closures.odl": closures_text}
odl_lang.resolve(carton_text, files=files, path="carton.odl")
odl_lang.resolve(carton_text, files=odl_lang.directory_files("designs"), path="carton.odl")
```

The command line reads imports from the file's directory, or from `--root DIR`.

The processor evaluates every statement of ODL 0.6 except `free` and `relate`
(constraint solving, E264) and designs of imported files used as components (E240).
Foldings are recorded as data (chapter 9), not simulated.

## Write DXF

```python
dxf_text = odl_lang.odl_to_dxf(source, {"L": "120mm"})      # ValueError when the dieline is invalid
dxf_text = odl_lang.to_dxf(result, annotations=False)         # from a resolved dieline
```

```sh
odl-lang resolve design.odl -p L=120mm -o design.json
odl-lang dxf design.odl -p L=120mm -p opening=tear -o design.dxf
odl-lang dxf design.odl --no-annotations --force -o draft.dxf
```

The DXF is AutoCAD R12 ASCII. Each line kind has its own layer: `CUT`, `CREASE`,
`SCORE`, `PERF`, `PERF_CREASE`, `HALF_CUT`, `KISS_CUT`, `UNTOOLED`, `GLUE_AREA`,
`GRAIN_MARK`, `ANNOTATION`, `TEXT`, `DIMENSION` and `NICK`. A custom kind has a layer
with its own name in capitals. `--no-annotations` / `annotations=False` leaves out texts,
dimensions, annotation lines, grain marks and glue areas. Construction lines are never
written.

Every physical line is written once (11.2): a hinge replaces the outline segment it lies
on, and two panels that share an edge write it once. Several pieces are laid out left to
right, 20 mm apart.

`dxf` and `odl_to_dxf` refuse an invalid dieline (11.4); `--force` / `force=True` writes it
anyway. The exit code of `resolve` and `dxf` is 1 when the dieline is invalid.
