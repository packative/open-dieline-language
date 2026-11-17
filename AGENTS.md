# AGENTS.md

Guidance for AI agents. Two cases: you want to write or read ODL, or you are changing
this repository.

## Writing or Reading ODL

ODL (Open Dieline Language) is a text language for packaging dielines. Draft 0.3.

Read in this order, stopping when you have enough:

1. `docs/agents/spec-card.md`: the whole language on one page. Read this before writing.
2. `docs/agents/index.md`: workflow, naming conventions, what you can and cannot rely on.
3. `examples/*.odl`: seven complete programs.
4. `docs/spec/`: the normative chapters, 00 to 13.
5. `docs/project/known-issues.md`: confirmed defects of this draft.

On the published site the same content is at `llms.txt` (index), `llms-full.txt`
(everything in one file) and `<page>/index.md` (any page as Markdown).

Facts to keep in mind:

- Evaluate what you write with the reference processor in `processor/`:
  `python -m odl check file.odl` (from `processor/`, or after `pip install ./processor`).
  It is a draft: `processor/README.md` lists what it does not support.
- The grammar is `grammar/odl.lark` (Lark, `parser="lalr"`, `lexer="basic"`).
- Use only statements, kinds and functions that the Spec Card lists.

## Changing This Repository

- `python tools/check.py` must pass: it parses every example, rejects every file in
  `tests/invalid/`, and parses every `odl` code block in `docs/` and `README.md`.
- `python -m pytest processor/tests -q` must pass. A change to the meaning of the
  language changes the processor and its tests in the same change.
- The figures are drawn by `python tools/build_figures.py`; run it after changing an example.
- `mkdocs build --strict` must pass. Every page needs a `description` in its front matter.
- A change to the language updates the chapter in `docs/spec/`, `grammar/odl.lark` if
  syntax changes, an example or code block that uses it, `docs/agents/spec-card.md`,
  and `CHANGELOG.md`, in one change.
- Complete programs live in `examples/` and are included into pages with a snippet line,
  never copied.
- Do not hand-edit `site/`; it is build output.
- This repository stands alone. Never name another product, tool or repository of any
  company in a file, a comment, a commit message or a pull request here, and do not
  link to one. Describe outside systems generically ("an existing template library",
  "a CAD system").
- Writing style: short declarative sentences, no exclamation marks, one term per concept
  (terms in `docs/spec/00-overview.md`, section 0.5).
