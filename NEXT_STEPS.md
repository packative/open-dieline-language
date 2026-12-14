# Next Steps

Where draft 0.5 stands and what is open. This file replaces a roadmap: it lists work,
not dates. The limits of the language itself are on the
Known Issues page (`docs/project/known-issues.md`).

## State

Draft 0.4 is complete as a text: specification chapters 0 to 13, the grammar, the schema
of the resolved dieline, ten examples with figures, the syntax checker and the
documentation site. Proposals 0002, 0003, 0005, 0006 and 0007 are accepted and written
into the specification.

Draft 0.5 has begun. Proposal 0008 (`merge`, the instance frame, designs used as
components) is accepted and written into the specification, with an eleventh example.

Not done: no draft is frozen, nothing is published, and no version is tagged.

## Decisions to take

| Decision | Options | Note |
|---|---|---|
| Freeze draft 0.4 | Tag `v0.4.0-draft` at the commit before draft 0.5 began, or freeze 0.5 instead | Until a tag exists, `master` is the draft |
| Publish the documentation site | Run the `docs` workflow once Pages is enabled | The workflow is manual. A site published from a private repository is public |
| Publish the syntax checker | Each release from `master` publishes `open-dieline-language` to PyPI (`release.yml`). The PyPI project and its trusted publisher must exist first | `odl-lang` is taken on PyPI by an unrelated project; the import name `odl_lang` and the command `odl-lang` stay |
| Label of a material | Keep `material board = carton { ... }`, or drop the label: `material board { ... }` | Open question 1 of proposal 0007. Dropping it changes every existing program |
| Governance | Company-owned until 1.0 with proposals in the open, or another model | Decide before the repository becomes public |
| Home | A domain for the site and for the schema `$id` | The schema uses a URN until then |
| Repository history | Keep it, or rewrite it before going public | The history holds files that were later removed from the language repository |

## Before the draft is frozen

1. **Review by practitioners.** A structural designer and a die maker read chapters 5,
   6 and 9 and the ten examples. Draft 0.1 was reviewed this way; 0.3 and 0.4 were not.
2. **Write twenty designs** across families (cases, folding cartons, crash-lock bottoms,
   trays, sleeves, mailers, displays, inserts, rigid boxes) with only the specification
   at hand. Every workaround becomes a proposal.
3. **Exercise Level 3.** Free values and relations (8.4) are specified, and no
   processor implements them. Either a processor solves the cookbook example and the
   rules are confirmed, or 8.4 moves back to "reserved" for 0.4.
4. **A second processor.** The rules have been exercised by one implementation. A second,
   written from the text alone, is the real test of the specification.
5. **Bring the Known Issues page up to 0.4.** It still tells the story of drafts 0.2 and
   0.3; the section "Still Open" is current.

## Open in the language

Each needs a proposal (`proposals/README.md`).

| Item | What is missing |
|---|---|
| Several boards under one wrap | A case with front, spine and back boards and gaps between them cannot be one `wrap` (5.12) |
| An attached panel on a chain | `on <edge>` takes one segment. A chain hinge joins two panels that already share the boundary (5.6) |
| Word-valued attributes from a parameter | `corner: mitre` cannot take an `enum` parameter; an option needs an `if` block (2.6) |
| Allowance on complex boards | A processor may refuse a wrap allowance on a board with a curved hinge, several hinges between two panels, or hinges in a ring (5.12) |
| Exchange mappings | Chapter 13 is informative and not confirmed against ISO 19593-1, CFF2 or DDES |
| Canonical form of source programs | Only the solved profile has one (11.5) |
| Verification with board thickness | An error below about one caliper passes (9.6) |
| Annotation detail | `anchor` of a `text` places it along its reading direction only; which height of the text sits at `at` is not defined (7.2). A `dimension` has no number format: decimals and unit of the shown value are left to the tool. No template of the library checked for 0.5 needs either yet |

## Housekeeping

- The README gallery shows six of the ten examples. Redraw it when the examples settle.
- The figures in `docs/assets/figures/` are drawn by a processor outside this
  repository. After an example changes, have them redrawn there.
- Set the repository description, topics and social preview
  (`docs/assets/readme/social-preview.png`) in the repository settings.
