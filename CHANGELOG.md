# Changelog

## 0.6 (2026-12-17)

- A text can place its baseline, centre or capital top at its anchor with
  `valign`, including in rotated and mirrored frames (7.2, proposal 0011).
- A dimension can display a length in a chosen `unit` with `decimals`
  from 0 to 9. An explicit `label` gives the complete text. Files declaring
  0.5 or earlier retain the previous presentation in the reference tools.
- The resolved schema `urn:odl:schema:0.6:resolved` carries the optional settings.
  Studio and the DXF exporter format measurements from the endpoints. The
  existing grammar accepts these attributes without new reserved words.

## 0.5 (2026-12-15)

The first released version of the language. Earlier versions were drafts.

A processor that reads 0.5 accepts the version lines `odl 0.4` and `odl 0.3`. A program
written for 0.4 stays valid unless it declares `merge` or `drawn` as a name, or places
a free component instance with `rotate` or `mirrored` whose body uses the directional
selectors, `width`, `height` or hinge directions (proposal 0008, part 2).

Added:

- `merge NAME [: role] from P, Q {, R}`: one panel whose region is the union of panels
  that share boundary; the shared boundary carries no line (5.13, proposal 0008). The
  merged names stop being panels; their hinges, holes, lines, texts and nicks go to the
  new panel. A merge may name exported panels of component instances, so the halves that
  two instances drew become one wall. Code E315.
- A design of an imported file may be used like a free component: its parameters with
  their ranges and defaults, its materials as parameters of type `material`, every
  entity exported (2.1, 7.5, proposal 0008).
- Example 10, a slotted case from two halves.
- `param ... drawn at <expr>`: the value a parameter is drawn at when it differs from the
  value it was given, such as a flap no taller than its wall (3.3, proposal 0010). The
  expression reads every parameter at its given value; the body, `show_when`, checks and
  outputs read the drawn value. A new evaluation step after binding (11.1, step 3).
  Warning W201 when the two values differ; E201 when the drawn value leaves the range.
  The resolved dieline gains `drawn` on a parameter.
- A board without thickness: `caliper` is a length of at least `0mm`, and `0mm` means
  that the geometry ignores the board; the defaults derived from the caliper follow it
  (4.2, proposal 0009). A caliper below `0mm`, stated or supplied, is E201.
  The schema allows a material `caliper` of 0.
- The Python package is published to PyPI as `open-dieline-language`; the name `odl-lang`
  is taken there. The import name `odl_lang` and the command `odl-lang` stay.
- The Python package `odl_lang` has a reference processor: `resolve` evaluates a design
  into the resolved dieline of chapter 11 with the diagnostics of chapter 12, and
  `to_dxf` / `odl_to_dxf` write it as DXF R12 with one layer per line kind. Command
  line: `odl-lang resolve` and `odl-lang dxf`. Imports are read through `files` (a
  mapping or a function; `directory_files` on the command line) and reported in a
  diagnostic's `file`. `free` and `relate` are not evaluated (E264); a design of an
  imported file used as a component is E240.
- ODL Studio (`studio/`): the program on the left, the resolved dieline on the right,
  with a toggle for every line kind and every custom kind, parameters, diagnostics and
  DXF download. A program may have several files: the main file and the components it
  imports. The editor highlights ODL, completes statements, kinds, components and their
  parameters, shows help on hover and underlines diagnostics.

Changed:

- Version line is `odl 0.5`.
- The body of a free component instance is evaluated in the instance frame: the piece
  frame moved to `at` and turned by `rotate`. Coordinates, angles, the directional
  selectors, `width`, `height` and the hinge direction (with `start`, `end`, `@`,
  `from ... to` and value pairs in `extend`) are read in it, so a component reads the
  same however it is placed (5.1, 5.3, 5.8, 7.5, proposal 0008). A mirrored instance is
  evaluated as if not mirrored and reflected afterwards.
- `merge` and `drawn` are reserved words.
- E205 also covers a design used as a component that declares a `piece`, a `wrap`,
  `free` or `relate`; E241 a design used as a component that uses itself.
- The schema of the resolved dieline is `urn:odl:schema:0.5:resolved`: a parameter gains
  `drawn` (proposal 0010); nothing else changes. The solved profile writes a merged panel
  as a free panel; it has no parameters and is unchanged by `drawn at`.

## 0.4 (draft, unreleased)

A processor that reads 0.4 accepts the version line `odl 0.3`. A program written for 0.3
stays valid unless it uses a print kind that was removed, or declares `wrap`, `free` or
`relate` as a name.

Added:

- `if` and `for` blocks inside a `path`: segments that an option adds, drops or repeats
  (5.5, proposal 0002). A segment name in a `for` block carries an index: `as tread[i]`.
- A `piece` inside an `if` block directly in a design: an option adds or removes a blank
  (2.5, proposal 0002).
- A curved hinge may be a chain of tangent arcs, Bézier segments and straight segments
  that bend to one side, declared with `hinge ... along` or `split` (5.6, proposal 0003).
- `wrap NAME on PIECE { ... }`: a piece derived from the board it covers,
  with turn-ins and corner cuts (5.12, proposal 0005). Codes E314 and W314. The resolved
  dieline gains `covers` on a piece.
- Level 3: `free` values and `relate` with `mate`, `align`, `symmetric` and `clearance`;
  the processor solves for the free values (8.4, proposal 0006). Codes E260, E262 to E264
  and W261. The resolved dieline gains `design.free`.
- Binding a material: the system that evaluates a design may supply any attribute of a
  material, as `<material>.<key>`; the values in the program are defaults (4.5,
  proposal 0007).

Changed:

- Version line is `odl 0.4`.
- Three more examples: a carton with options, a rigid box with a wrap, a tray with a
  curved front.
- The second name of a `material` is a free label without meaning; there is no list of
  classes and no W401. The default `bend_radius` follows `flute` and `walls`.
- The class `print` of a kind is renamed `marking`; it holds `glue_area` and `grain_mark`.
- The material of a `wrap` is optional.

Removed (proposal 0007):

- The kinds `bleed`, `safety`, `varnish_free`, `registration` and `emboss`: print and finishing
  areas and steps are derived from the cut outline by the system that prepares the print. A design
  that must carry one uses a custom kind.
- The kinds `foil`, `braille` and `drill`, which proposal 0004 had added earlier in this
  draft; proposal 0004 is withdrawn.
- The process keys `bleed`, `safety` and `print_face`.
- The material attributes `grammage`, `stiffness_md`, `stiffness_cd`, `outside`,
  `inside` and `name` as defined keys; unknown keys are still passed through.
- `free` and `relate` are reserved words.
- `wrap` is a reserved word.
- The schema of the resolved dieline is `urn:odl:schema:0.4:resolved`.
- E307 no longer rejects a curved hinge of several segments; it reports a corner in the
  chain, a crossing, an inflection, or a hinge that ends where it starts.
- E205 also covers a `piece` in a block that is not directly in the design and a block
  that mixes pieces with geometry; E204 a design that resolves to no piece.

## 0.3 (draft, unreleased)

Makes ODL able to carry an existing library of parametric templates.
Programs written for 0.2 stay valid after changing the version line, unless they declare
one of the new reserved words as a name.

Added:

- `fillet` and `chamfer` on a path segment: the corner at its end; `0mm` is sharp.
- `follow` in a path: append an open path, optionally `reversed`, `mirrored`, rotated.
  Components may export a path, so a component can supply a run of outline.
- `group` and `mirror ... about <line>`; `mirrored` on `use` and on a placement;
  `axis(point, angle)`.
- Strings with translations: `"Inner length" [ko: "...", ja: "..."]`, for every title,
  label and message; labels on enumerated values.
- Parameter attributes `role`, `group`, `show_when`, `step`; `output` values.
- `table`: constants indexed by an enumerated value.
- A conditional call in `use`; `<component>.defaults.<parameter>`.
- Process defaults `perf_cut`, `perf_tie`, `perf_crease_cut`, `perf_crease_crease`.
- Folding `defaults` by line kind with `fold all to defaults`; `panel_at`, `hinge_at`.
- `dimension` statement; kind `grain_mark`; piece attributes `count` and `grain_axis`.
- Fit relation `crosses` for pieces that interlock at an angle; indexed pieces in `fit`.
- Built-in warning W321: a drawn fold line crosses a cut. Codes E243, E313.
- Example 06, a counter tray.
- Reserved words: `about`, `chamfer`, `dimension`, `fillet`, `follow`, `group`,
  `mirror`, `mirrored`, `output`, `reversed`, `table`.

For designs taken over from other systems:

- Several hinges between the same two panels (crease, perforation, crease on one line).
- A hinge on the edge of a hole: a panel inside a window of another.
- Kind `untooled` for an outline segment no tool works on.
- Folding attribute `verify: false`: a recorded folding that is not checked.
- One-sided parameter ranges: `in 5mm..*`, `in *..50mm`.
- Coinciding outline segments of two panels are one line.

Syntax checker (new, in `validator/`):

- Python package `odl_lang`: the grammar, `parse`, `check` (E100, E101),
  `reserved_words`; command line `odl-lang check`.

Changed:

- Version line is `odl 0.3`.
- `min_gap` accepts `fold_line` for every kind that can be a hinge; the process key is
  `min_cut_fold_gap`. With no pair to measure, `min_gap` is infinite.
- `perf` and `perf_crease` take their lengths from the process when they state none.
- A design-level `let`, `require`, `check`, `output` or `table` may stand beside `piece`
  blocks.

Clarified after the second library run (no change of syntax):

- 5.9: an outline that touches itself at one point is not simple (E301); a spike is
  defined (straight or curved, any length, no enclosed area) and removed before the check.
- 5.6: shared boundary is matched with the tolerance, so a hinge without `along` also
  takes free edges within the tolerance of each other; converters should state `along`.

## 0.2 (draft, unreleased)

Response to the review of draft 0.1. Programs written for 0.1 need changes.

Changed:

- Version line is `odl 0.2`.
- Coordinates in `draw ... in <panel>` are x right, y up: from the lower-left corner of
  an attached panel, from the `at` point of a free panel. The hinge frame is used only for the `path` outline of an
  attached panel.
- `width`, `height` and `center` of a panel are measured on the blank. New: `depth`.
- A pair of values in `extend` is (left, right) or (bottom, top). Edge `start`, `end`
  and `@` follow the same direction.
- Entities, hinges and words (roles, kinds, join types, enum values) have separate
  namespaces. Reserved words may follow `.` and be attribute keys and argument names.
- A cut takes effect where its statement stands.
- Lengths are compared with the drawing tolerance. `min_gap` ignores lines that touch.
- `crease(side:)` is the face the rule enters; a hinge folds away from the face its
  tool enters.
- `perf` and `perf_crease` have no default lengths; `nick_width` has no default.
- Fit placement has no thickness terms and a right-handed base frame.
- Default folding tolerance is the largest caliper plus 0.2 mm.

Added:

- `on <edge> from a to b`: attach to part of an edge.
- Edge joins (`join contact corner: a.right to b.left`) and slot joins
  (`join lock catch: tab through slot_line`), with verification rules.
- `a ~ b` names the hinge between two panels; `hinge ... along <path>`.
- Kinds `score`, `kiss_cut`, `emboss`; arguments `rule`, `tool`, `bridges`,
  `bridge_width`; zipper `angle` and `direction`; custom `x_` kinds; classes.
- `text` statement. Extension attributes (`x_...`) on any statement.
- Free components (`use ... at <point>` or on nothing) and component parameters of type
  `panel`, `edge`, `point`, `material`. `require` inside components and pieces.
- `if` inside a folding and inside a step. Indexed names in `split ... into`.
- Material attributes `inside_loss`, `outside_gain`, `ref`. Metadata keys `scheme`,
  `code`, `edition`, `dimensions`, `joint`, `revision`.
- Exact construction of `extend`; rules for arcs, rounded rectangles, overlap and edges
  interrupted by a notch.
- Chapter 13, informative exchange mappings. Evaluation limits. New diagnostic codes.
- Reserved words `from`, `through`, `text`.

Grammar:

- No lookahead and no terminal priorities.
- A path has exactly one `move`, first; nothing follows `close`.
- Strings accept only the escapes `\"` and `\\`.

## 0.1 (draft, unreleased)

First draft of the language.

- Block syntax with parameters, units, expressions and derived values.
- Panels attached edge to edge, hinges, splits, shape functions and paths.
- Line kinds with arguments: `cut`, `crease`, `perf`, `perf_crease`, `half_cut`; nicks;
  annotation kinds.
- Materials, process block, requirements and checks.
- Components with exported entities; loops and conditions.
- Foldings: steps, signed angles, joins, multi-piece fits; reference kinematics.
- Resolved dieline (JSON Schema) and the solved profile.
- Curved hinges (one arc or Bézier segment); their fold angle is recorded, their folded
  shape is outside the language.
- Loops over lists of panels, with entity-indexed names (`top[front]`).
- Placement rules for every `fit` relation; layout rule for dashed line kinds.
- Normative Lark grammar, five examples, negative samples and a grammar check.
- Documentation site (MkDocs, Packative brand theme) published with GitHub Pages:
  tutorial, concepts, cookbook, folding guide, example pages with flat layouts,
  reference, known issues, FAQ.
- For AI agents: `llms.txt`, `llms-full.txt`, a Markdown copy of every page, a spec card
  sized for a prompt, and `AGENTS.md`.
