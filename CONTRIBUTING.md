# Contributing

The current release of the language is 0.6. Until 1.0, a minor version may change any
part of it.

## Reporting a defect

Open an issue with the "Defect report" form. Give the smallest program that shows the
defect, what you expected with the section that says so, and what happens instead.
Confirmed defects are listed in `docs/project/known-issues.md`. A wrong drawing or a
wrong evaluation is a defect of the processor that produced it, and is reported there.

## Branches and pull requests

- `development` takes every pull request. `master` takes only `development` (a release)
  or a `hotfix/*` branch. Both are protected: changes arrive by pull request with
  passing checks.
- The title of a pull request is a Conventional Commit: `type(scope): summary`, such as
  `feat(processor): read imports` or `fix(spec): range of caliper`. Types: `feat`,
  `fix`, `perf`, `revert`, `docs`, `refactor`, `test`, `build`, `ci`, `chore`. A `!`
  after the type (`feat!:`) marks a change that breaks programs or the package API.
- A pull request into `development` is squashed, so its title becomes the commit. A
  release (`development` into `master`) is a merge commit, so `master` keeps every commit.

### Branch names

A branch is named `type/summary`: the type of its Conventional Commit title, a slash,
and a short summary in lower case with hyphens.

| Branch | For |
|---|---|
| `feat/read-imports`, `fix/caliper-range` | A change of that type into `development` |
| `docs/folding-guide`, `ci/release-baseline` | The same, for the types that do not release |
| `proposal/NNNN-title` | A new proposal under `proposals/`, with its number |
| `spec/NNNN-title` | The chapters and grammar that carry out proposal NNNN |
| `hotfix/summary` | A fix that goes straight into `master` |

Use the same type in the branch name and in the title. A pull request from
`fix/caliper-range` is titled `fix(spec): range of caliper`.

### Commit messages

Commits on a branch are Conventional Commits too: `type(scope): summary`, the summary in
the imperative and in lower case, with no full stop. Only the pull request title reaches
`development`, but a readable history makes the review easier. The scope names the part
of the repository: `spec`, `grammar`, `schema`, `examples`, `processor`, `studio`,
`docs`, `ci`.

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
  in `validator/` (syntax checker and reference processor), ODL Studio in `studio/`, and
  the agent skill and local MCP server in `skills/` and `tools/agents/`. Other
  evaluators, renderers and converters are separate projects.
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

The language is versioned `major.minor` (the `odl` line of a program). Before 1.0, a
minor version may break programs. From 1.0, a minor version only adds; a program valid
in 1.x stays valid, with the same result, in every later 1.y.

The repository is released as `vX.Y.Z`, and `X.Y` is the language version: `VERSION`
in `validator/odl_lang/__init__.py`, the `odl` line of the examples. Release `v0.5.3`
holds language 0.5. Only `Z` comes from the commit titles since the last release:

- `feat`, `fix`, `perf` and `revert` raise the patch version, a breaking change too;
  the other types do not release.
- A change of the language version raises `X.Y`: the first release after it is
  `vX.Y.0`, whatever the commit types. The release fails if its version does not start
  with the language version (`tools/release_version.py`).
- Every push to `development` opens, or brings up to date, the release pull request
  from `development` into `master` (`release-pr.yml`). It lists the commits it brings.
  A maintainer releases by merging it, with a merge commit.
- Every merge into `master` that brings a `feat` or `fix` is a release: a tag, a GitHub
  release with notes grouped by type, and the Python package `open-dieline-language` as
  wheel and sdist, on the GitHub release and on PyPI.
- Every such merge into `development` is a prerelease `vX.Y.Z-next.N` on the `next`
  channel. Its Python package is `X.Y.Z.devN`, since Python versions have no `next`,
  and it is published to PyPI too. `pip install open-dieline-language` takes the last
  release; `pip install --pre open-dieline-language` takes the last prerelease.
- Nothing is committed back: the version in `validator/pyproject.toml` is set only in
  the release build. `CHANGELOG.md` stays the hand-written record of the language; the
  GitHub releases are the record of each version.
