# Proposal 0011: A conformance suite (target: 0.4)

Status: proposed.

## Motivation

The rules of the specification have been exercised by one processor. A second
implementer has no way to know whether a different result is their bug or an unclear
rule, and a user has no way to know what "supports ODL" means for a tool. A language is
a standard only when conformance can be tested without reading anyone's code.

## Proposed additions

A directory `conformance/` in this repository. Data only, no code: programs, expected
results and a manifest. Running it is the work of each processor.

### 1. Content

| Part | Content | Tests level |
|---|---|---|
| `syntax/valid/`, `syntax/invalid/` | Programs the grammar accepts or rejects (the current `tests/invalid/` moves here) | 0 |
| `resolve/<case>.odl` + `<case>.resolved.json` | The expected resolved dieline of each example and of small programs, one per rule of chapters 3 to 8 | 1 |
| `errors/<code>-<n>.odl` | At least one program per error and warning code of chapter 12, with the expected code and the name of the entity it is reported on | 1, 2 |
| `folding/<case>.odl` + `<case>.folding.json` | Expected fold trees, panel positions in the reference model, and the verdict of every join | 2 |
| `solved/<case>.odl` | Expected solved profiles, and round trips: resolving the solved profile gives the same dieline | 1 |
| `manifest.json` | Every case with its level, the chapter and rule it tests, and the comparison to use | all |

### 2. Comparison rules

Normative, in a new section of chapter 11:

- Coordinates and lengths compare equal within the drawing `tolerance` of the case.
- Angles compare within 0.01°.
- Names, kinds, roles, attributes and the order of segments in an outline compare exactly.
  An outline MAY start at a different vertex; the direction is fixed.
- Diagnostics compare by code and entity. Message text is free. Extra warnings are allowed;
  extra errors are not.
- Arrays the specification leaves unordered compare as sets; the manifest names them.

### 3. Claims

A processor that claims a level MUST pass every case of that level and below, and SHOULD
publish the suite version and the cases it skips. The levels of chapter 0 are unchanged.

### 4. Maintenance

A change to the language adds or updates cases in the same pull request
(`CONTRIBUTING.md`). An expected result is accepted when two independent processors
produce it, or when it is derived by hand in the pull request.

## Not proposed

- A test runner or a reference processor in this repository.
- Certification. A claim is the processor author's statement.

## Compatibility

No program changes. `tests/invalid/` moves; `tools/check.py` follows.

## Open questions

1. Until a second processor exists, expected results come from one implementation. Mark
   such cases `provisional` in the manifest?
2. Should rendering (SVG) have reference images, or stay untested as presentation?
