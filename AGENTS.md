# AGENTS.md

Guidance for AI agents. Two cases: you want to write or read ODL, or you are changing
this repository.

## Writing or Reading ODL

ODL (Open Dieline Language) is a text language for packaging dielines. Version 0.6, released.

Read in this order, stopping when you have enough:

1. `docs/agents/spec-card.md`: the whole language on one page. Read this before writing.
2. `docs/agents/index.md`: workflow, naming conventions, what you can and cannot rely on.
3. `examples/*.odl`: eleven complete programs.
4. `docs/spec/`: the normative chapters, 00 to 13.
5. `docs/project/known-issues.md`: confirmed defects of this version.
6. `NEXT_STEPS.md`: open decisions and open work.

On the published site the same content is at `llms.txt` (index), `llms-full.txt`
(everything in one file) and `<page>/index.md` (any page as Markdown).

Facts to keep in mind:

- An agent can install the ODL skill or connect the local MCP server in
  `tools/agents/`. `docs/agents/index.md` lists the server's tools and their results.
- Check the syntax of what you write: `pip install ./validator` (from PyPI: `pip install open-dieline-language`), then
  `odl-lang check file.odl`. Then evaluate it: `odl-lang resolve file.odl` prints the
  resolved dieline with its diagnostics, `odl-lang dxf file.odl -o file.dxf` writes DXF.
- The grammar is `grammar/odl.lark` (Lark, `parser="lalr"`, `lexer="basic"`).
- Use only statements, kinds and functions that the Spec Card lists.

## Changing This Repository

- `make all` runs every check below. `make help` lists the targets.
- `python tools/check.py` must pass: it parses every example, rejects every file in
  `tests/invalid/`, and parses every `odl` code block in `docs/` and `README.md`.
- `python -m pytest validator/tests studio/tests tools/agents -q` must pass, and
  `pnpm test` and `pnpm build` in `studio/web`.
- **Scope of this repository:** the language (specification, grammar, schema,
  examples, proposals), its documentation, the Python package in `validator/` (the
  syntax checker and the reference processor: evaluation, DXF export), ODL Studio in
  `studio/` (editor, preview), and the agent skill and local MCP server in
  `tools/agents/`, which call the reference processor. Other importers, exporters and
  renderers are separate projects.
- The reference processor follows the specification. A change to the language updates
  the processor in the same change, and every example must resolve as valid and match
  `schema/odl-resolved.schema.json` (`validator/tests/test_resolve.py`).
- ODL Studio's preview reads only the resolved dieline (11.3) and draws each line once
  by the rule of 11.2, like the DXF export (`studio/web/src/odl/tooling.test.ts`). Its
  colours are the tokens in `studio/web/src/styles.css`; do not hardcode others. The
  SVG preview of the MCP server reads the same tokens.
- The figures in `docs/assets/figures/` are static files drawn by a processor outside
  this repository. After changing an example, have them redrawn there.
- `mkdocs build --strict` must pass. Every page needs a `description` in its front matter.
- A change to the language updates the chapter in `docs/spec/`, `grammar/odl.lark` if
  syntax changes, an example or code block that uses it, `docs/agents/spec-card.md`,
  and `CHANGELOG.md`, in one change.
- Complete programs live in `examples/` and are included into pages with a snippet line,
  never copied.
- Do not hand-edit `site/`; it is build output.
- Pull requests go to `development`; only `development` or `hotfix/*` goes to `master`.
  A pull request title is a Conventional Commit (`feat(processor): ...`); releases and
  their notes are computed from these titles (`CONTRIBUTING.md`, Versioning).
- Name a branch `type/summary` with the type of its title (`fix/caliper-range`), or
  `proposal/NNNN-title` and `spec/NNNN-title` for a proposal and its chapters. Commits
  on the branch are Conventional Commits too (`CONTRIBUTING.md`, Branch names).
- This repository stands alone. Never name another product, tool or repository of any
  company in a file, a comment, a commit message or a pull request here, and do not
  link to one. Describe outside systems generically ("an existing template library",
  "a CAD system"). One exception: the attribution to the publisher, Packative
  (packative.com), and to Packative CAD as a user of ODL, in the site footer
  (`mkdocs.yml`, with the Packative logo in `tools/theme/partials/copyright.html`), the
  Status section of `docs/index.md` and the FAQ. Keep it there and
  nowhere else.
- Writing style: short declarative sentences, no exclamation marks, one term per concept
  (terms in `docs/spec/00-overview.md`, section 0.5).
