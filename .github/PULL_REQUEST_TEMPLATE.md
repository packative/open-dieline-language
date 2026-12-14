<!-- Target branch: development. Title: a Conventional Commit, such as
"feat(processor): read imports" or "fix(spec): range of caliper". Branch: type/summary
with the same type, such as fix/caliper-range (CONTRIBUTING.md). -->

## What changes

<!-- One or two sentences. Link the issue: "Closes #NN". -->

## Kind of change

- [ ] Language: syntax or meaning (needs a proposal under `proposals/`)
- [ ] Defect fix in the specification, the grammar or the schema
- [ ] Syntax checker (`validator/`)
- [ ] Examples
- [ ] Documentation only

## Checks

- [ ] `python tools/check.py` passes.
- [ ] `python -m pytest validator/tests -q` passes.
- [ ] `mkdocs build --strict` passes.

## For a change to the language

Delete this section if it does not apply. All of these are in this pull request:

- [ ] The proposal `proposals/NNNN-title.md`, and its row in `proposals/README.md`.
- [ ] The chapter in `docs/spec/`.
- [ ] `grammar/odl.lark`, if syntax changes.
- [ ] An example or code block that uses the change.
- [ ] A negative sample in `tests/invalid/`, if the grammar enforces a new rule.
- [ ] A code in chapter 12 for every new error.
- [ ] `docs/agents/spec-card.md`.
- [ ] `CHANGELOG.md`.

## Notes for the reviewer

<!-- What it breaks, what is left open, and whether figures in docs/assets/figures/ need a redraw. -->
