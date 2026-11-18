# Proposal 0008: Canonical formatting of source programs (target: 0.4)

Status: proposed.

## Motivation

Only the solved profile has a canonical form (11.5). Source programs are written by
people and by language models in whatever layout they choose. Two programs that mean
the same then differ in every line, a review shows noise, and a model fine-tuned on
mixed layouts learns none of them well.

## Proposed change

A new section, "Canonical source form", in chapter 2. A program is canonical when a
conforming formatter returns it unchanged. Formatting never changes meaning, never
reorders statements and never rewrites an expression or a number.

Rules:

1. **Encoding.** UTF-8, no byte order mark, lines end with one line feed, the file ends
   with one line feed, no trailing spaces.
2. **Indentation.** Two spaces per block level. No tabs.
3. **One statement per line.** A block with one short statement MAY stay on one line if
   the line fits in 100 columns: `step "Close" { fold lid to 90deg }`.
4. **Braces.** An opening brace ends its line, after one space. A closing brace stands
   alone, at the indentation of the statement that opened the block. `else` follows the
   closing brace on the same line.
5. **Spaces.** One space after `:` and `,`, none before. One space around binary
   operators and `=`. None inside parentheses or brackets. None between a function or
   kind name and its `(`.
6. **Line length.** 100 columns. A longer statement breaks after a comma of its
   outermost argument list, the continuation indented by four spaces. A `path` with more
   than two segments always takes one segment per line.
7. **Blank lines.** One blank line between groups of statements of different kinds
   (parameters, materials, panels, linework, foldings) and before a block statement.
   Never two in a row. None after an opening brace or before a closing one.
8. **Attribute blocks.** Two spaces between attributes on one line; one attribute per
   line when the block does not fit.
9. **Comments.** Kept as written. A comment on its own line takes the indentation of
   the next statement; a trailing comment is separated by two spaces.
10. **Literals.** Unchanged. `90mm` is not rewritten to `9cm`, `0.50` not to `0.5`.
11. **Strings.** Unchanged, including translations and their order.

The syntax checker in this repository gains `odl-lang format` and `odl-lang format
--check`, since formatting needs only the grammar.

## Not proposed

- Ordering of statements, parameters or attributes.
- Renaming, or aligning `=` signs in columns.

## Compatibility

No program changes meaning. The examples and the code blocks of the documentation are
reformatted once.

## Open questions

1. 100 columns or 88?
2. Should rule 3 exist, or is every block multi-line?
