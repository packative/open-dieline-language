# Contributing

The language is a draft. Until 1.0, any part of it may change.

## Reporting a defect

Open an issue with the "Defect report" form. Give the smallest program that shows the
defect, what you expected with the section that says so, and what happens instead.
Confirmed defects are listed in `docs/project/known-issues.md`. A wrong drawing or a
wrong evaluation is a defect of the processor that produced it, and is reported there.

## Proposing a change

1. Open an issue with the "Language change" form. State the problem with a concrete
   dieline that cannot be written, or is awkward to write, today.
2. For a change to syntax or semantics, add a proposal under `proposals/NNNN-title.md`:
   motivation, the change to the grammar and to the chapters, examples before and after,
   and what it breaks.
3. A change to the language always updates, in one pull request: the chapter in `docs/spec/`,
   `grammar/odl.lark` if syntax changes, at least one example or code block that uses
   it, a negative sample in `tests/invalid/` if it adds a rule the grammar enforces, and
   `CHANGELOG.md`.

## Rules for the specification

- The grammar file is normative for syntax; the chapters are normative for meaning.
- This repository takes changes to the language, its documentation, the Python package
  in `validator/` (syntax checker and reference processor) and ODL Studio in `studio/`.
  Other evaluators, renderers and converters are separate projects.
- A change to the grammar keeps `python -m pytest validator/tests -q` passing.
- Every `odl` code block in `docs/` and `README.md` must parse. `python tools/check.py`
  verifies this and runs in CI.
- Use the terms of chapter 0.5. One term per concept.
- State requirements with MUST, SHOULD and MAY. Give every new error a code in chapter 12.

## Rules for the documentation

- Every page starts with a `description` in its front matter: one sentence that says
  what the page answers. It becomes the page's entry in `llms.txt`; the build fails
  without it.
- Complete programs live in `examples/` and are included into pages, never copied.
- Write for a reader who arrives at the page alone, from a search or from an agent.

## License of contributions

Contributions are accepted under the Apache License 2.0, the license of this repository.

## Versioning

`major.minor`. Before 1.0, a minor version may break programs. From 1.0, a minor version
only adds; a program valid in 1.x stays valid, with the same result, in every later 1.y.
