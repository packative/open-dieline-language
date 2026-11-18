# Proposal 0010: A standard component library (target: 0.4)

Status: proposed.

## Motivation

Every carton program redraws the same parts: a tuck closure, a dust flap, a glue flap
with tapered ends. The examples of this repository each define their own. A model that
writes ODL spends most of its tokens on these parts and makes most of its mistakes
there. A shared, verified set of components makes a typical program a third shorter and
moves the hard geometry into text that was reviewed once.

## Proposed additions

### 1. The library

A directory `std/` in this repository, one file per family, each a set of `component`
definitions in plain ODL 0.4 with no special status in the grammar.

| File | Components |
|---|---|
| `std/closures.odl` | `tuck_closure`, `tuck_closure_slit_lock`, `friction_lock`, `lid_flap` |
| `std/bottoms.odl` | `crash_lock_bottom`, `snap_lock_bottom` (1-2-3 bottom), `auto_bottom` |
| `std/flaps.odl` | `glue_flap`, `dust_flap`, `dust_flap_slit`, `rsc_flap` |
| `std/handles.odl` | `hand_hole`, `carry_handle`, `handle_reinforcement` |
| `std/retail.odl` | `hang_tab`, `euro_hole`, `tear_strip`, `thumb_notch`, `window` |
| `std/locks.odl` | `tab_and_slot`, `corner_lock`, `foot_lock` |

Every component:

- takes lengths as parameters with defaults that scale with the edge it is placed on,
  and `require` statements for its own limits;
- exports its panels and the paths a parent outline may `follow`;
- has roles on its panels (`tuck`, `dust`, `glue`, `lock`), so a folding can use
  `fold all to defaults`;
- carries labels in English, Korean and Japanese;
- comes with one complete example program and a figure.

### 2. Importing it

```text
import std "closures" as closures

use top: closures.tuck_closure(W, tuck_depth: 14mm) on back.top
```

`import std "<name>"` reads `std/<name>.odl` of the library version that matches the
program's version line. A processor ships the library or is given its path; it MUST NOT
fetch it from a network (11.1).

### 3. Versioning

The library is versioned with the language. A change to the geometry of a published
component is a breaking change and follows the versioning rules of `CONTRIBUTING.md`.

Grammar sketch:

```text
import: "import" ["std"] STRING "as" NAME
```

## Not proposed

- Whole box styles as components (a complete regular slotted container). Those are
  designs; they belong in `examples/`.
- Components that need constructs not yet in the language.

## Compatibility

`std` becomes a reserved word. Existing imports are unchanged.

## Open questions

1. Which standard do the names follow where one exists, and which names are used where
   regional practice differs?
2. Does the library need conditional path segments (proposal 0002) first, so one
   `tuck_closure` can cover the variants with and without slit locks?
