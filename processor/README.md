# ODL reference processor

A reference processor for ODL 0.3 (draft). It parses a program with the normative
grammar in `grammar/odl.lark`, evaluates it as chapter 11 of the specification
describes, and writes the resolved dieline as JSON, as SVG, or as ODL in the solved
profile.

The processor is a draft, like the language. It follows the specification text. Where
the text is open, it takes the most reasonable reading and does not guess silently: a
construct it does not implement raises the diagnostic `X-UNSUPPORTED` with the name of
the construct and its position.

## Conformance

The processor supports Level 0 and Level 1, and the part of Level 2 listed below.

| Area | Supported |
|---|---|
| Parsing | The whole grammar, with source positions (E100, E101). |
| Values | Units, dimension rules, plain-number rules, comparison with the drawing tolerance, all built-in functions. |
| Declarations | `param` with ranges and overrides, `let`, `table`, `output`, `material`, `process`, `meta`, `drawing`, `piece`, translated strings, extension attributes. |
| Shapes | `rect` (round, chamfer, origin), `circle`, `ellipse`, `slot`, `polygon`, `path` with lines, arcs by radius and by bulge, Bezier segments, `fillet`, `chamfer`, `follow`, `extend` with inset, taper, round and chamfer pairs. |
| Panels | Free panels (`at`, `rotate`, `mirrored`), attached panels on straight and curved edges, `from ... to`, path outlines in the hinge frame, directional selectors, edge identity. |
| Hinges | By attaching, and `hinge a ~ b` with `along`, `angle` and `relief`. |
| Linework | `draw` in a panel or a piece, holes and notches applied where the statement stands, slits, `text`, `dimension`, `nick`, every line kind and custom `x_` kinds. |
| Control flow | `for` over ranges and lists, `if`, indexed and qualified names. |
| Reuse | `component` and `use` on an edge, at a point or alone; exports; conditional calls; `mirrored`; `component.defaults`; `group` and `mirror`. |
| Rules | E301, E302, E304, E305, E306, E307, E310 to E313, E330, W310, W320, W321. |
| Checks | `require`, `check` with both sides reported, `min_gap`, `bounds`, the process gap check. |
| Foldings | Steps, `all` and `defaults`, bases, joins, fits, the implicit `default` folding. |
| Level 2 | The reference kinematics of 9.4. Face joins and edge joins inside one piece are verified at the end of every step (E421). Closing hinges are verified (E420). |

Not supported:

- `split` and `import` (`X-UNSUPPORTED`).
- Counted pieces as separate blanks: `count` is recorded, an index on a piece is refused.
- Slot joins, joins between pieces and fit placements. They are recorded. A join of
  these kinds carries no `verified` field and gives the warning `X-UNVERIFIED`.
- W422, E404 and the verification of `crosses` fits.
- The expansion of `perf` and `perf_crease` into single cuts (6.1). The pattern is
  carried as arguments of the kind.

## Geometry

Outlines are kept as exact segments: lines, circular arcs and cubic Bezier segments.
Flattened copies are used only for overlap, containment and area tests. A hole keeps its
exact shape. A notch is cut by splitting the outline and the cut at their intersection
points; when a cut touches an existing hole, the result falls back to a polyline with a
chord error of 0.001 mm. An ellipse is four Bezier segments.

In the JSON output a hole is listed in `holes` of its panel and as a closed line under
`lines`. A notch is part of the outline and is not listed as a line. An outline segment
that lies on a hinge carries no `kind`; the hinge is listed once, under `hinges`.

## Install

Python 3.10 or later. From the root of the repository:

```
pip install -e processor
```

The dependencies are `lark`, `shapely` (2 or later) and `numpy`. The grammar is read from
`grammar/odl.lark` of the repository; set `ODL_GRAMMAR` to use another copy.

## API

```python
import odl

result = odl.resolve(source, params={"L": "120mm", "window": False}, design=None)
result["valid"]          # False when an error was raised or a check failed
result["diagnostics"]    # code, severity, message, line, column, values

svg = odl.to_svg(result)         # flat drawing, pieces side by side
text = odl.to_solved(result)     # the solved profile (11.5)
```

`resolve` returns a dict that follows `schema/odl-resolved.schema.json`. A parameter
override is a number in mm, degrees or seconds, a bool, or a string such as `"120mm"`
or the name of an enumerated value. `resolve` does not raise for an error in the
program; it returns the diagnostics.

## Command line

```
python -m odl resolve FILE.odl [--set NAME=VALUE ...] [--json OUT] [--svg OUT] [--solved OUT]
python -m odl check FILE.odl [--set NAME=VALUE ...]
```

`check` prints each diagnostic as `file:line:col: CODE message` and exits with code 1
when the design is not valid. `resolve` without an output option prints the JSON.

## Tests

```
python -m pytest processor/tests -q
```

The tests resolve every file in `examples/`, validate the output against the schema,
compare panels, hinges and lines with hand-computed values, raise each diagnostic on
purpose, and send every example through the solved profile and back.
