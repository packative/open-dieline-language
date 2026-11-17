# Proposal 0001: Cover an existing template library (target: 0.3)

Status: accepted into draft 0.3. The syntax below is the sketch that was proposed; where
it differs from the specification, the specification holds. Differences: translations
are written in square brackets after a string; `defaults` in a folding takes a colon;
a fillet is written `fillet`, not `round`; a mirrored instance needs no axis; a table
has no `by` clause.

## Motivation

ODL must be able to carry a production library of parametric dieline templates, not only
new designs. Draft 0.2 was measured against one such library: 523 active templates
(corrugated and folding-carton standards, displays, bags, labels, rigid boxes), of which
183 are composites that insert 92 shared sub-dies. Every template was generated and
inspected by script.

What the survey found the templates use:

| Feature | Templates | In 0.2 |
|---|---|---|
| Lines and circular arcs only (no ellipses, splines, text) | 523 | yes |
| Cut, crease, perforation, cut-crease | 519 / 483 / 46 / 17 | yes; perforation lengths are required in 0.2 and the library stores none |
| Parameters: lengths, options (enum), switches (bool) | 522 / 219 / 154 | yes |
| Conditions on options; trigonometry; `sqrt`, `floor`, `ceil` | 295 / 121 / 128 | yes |
| Sub-dies placed with translation and rotation | 183 / 27 | yes |
| Sub-dies placed **mirrored** | 116, plus 14 local mirrors | no |
| Sub-dies that are **open fragments** closed by the parent outline | 123 composites, 57 sub-dies | no |
| **Fillet by intersection**: join two lines at their intersection with a radius | 145 | no |
| Sub-die **chosen by an option**; parent reads a sub-die's default | 56 / 66 | no |
| Labels and names in **several languages** | 523 | no |
| **Main-dimension roles**, linked dimensions, option-gated parameters | 466 / 15 / 96 | no |
| **Lookup tables** (allowances by board grade) | 25 | no |
| **Dimension lines** authored in the template; grain marks | 42 / 9 | no |
| Default **fold angle by line kind**; angles saved per design | 98 / 59 | partly |
| Several blanks per design; the five fit relations | 58 | yes |
| Identical pieces in a set; pieces at an angle (partitions) | 3 / 1 | no |
| Loops | 5 | yes |

Two findings shape the migration more than any single construct:

1. **No template builds panels.** All of them emit loose typed lines; panels and folds
   are recovered afterwards. Moving a template to the solved profile (Level 0) is
   automatic for about 89% of them, but it loses parameters, options and structure.
   Moving one to parametric ODL (Level 1) needs its construction rewritten panel-first.
   By estimate, about 20% lift cleanly (all-rectangular panels), about 35% with path
   panels, about 55% once a fillet construct exists; the composites need mirror and
   fragments first.
2. **Composites share outline, not panels.** A glue flap or half a closure is a run of
   boundary that the parent closes. ODL components contribute whole panels.

## Proposed additions

Ranked by the number of templates each unlocks.

### 1. Mirror (130 templates)

An instance of a component, or a named group of statements, reflected about an axis.

```text
use left_lock: side_lock(depth: 12mm) on body.left mirrored
group right_half { ... }
mirror left_half: right_half about body.center_line
```

- `mirrored` on `use ... on <edge>` reflects the instance about the perpendicular through
  the middle of the edge. On `use ... at <point>` it takes an axis: `mirrored x` or
  `mirrored y`.
- `group` names a set of statements; its entities are `group.name`.
- `mirror NEW: GROUP about <line>` declares the reflected copies as `NEW.name`. Pairs
  such as `(left, right)` swap; `inside` and `outside` do not.
- Reserved word `mirror` is already set aside (1.6). New: `group`, `mirrored`, `about`.

### 2. Fillet in a path (145 templates)

A corner between two consecutive path segments rounded or chamfered where they meet.

```text
path {
  move (0mm, 0mm)
  line to (40mm, 0mm) round 3mm
  line to (40mm, 25mm) round 0mm
  line to (0mm, 25mm)
  close
}
```

- `round r` and `chamfer c` after a segment treat the corner at its end point, between
  it and the next segment. `0mm` is a sharp corner, so one expression covers both.
- Defined for line-line and line-arc corners. The radius MUST fit both segments (E303).
- The named edge keeps its name; the fillet arc belongs to neither.

### 3. Outline fragments (123 composites)

A component may export an open path, and a path may follow it.

```text
component glue_flap_run(width: length, taper: angle = 15deg) {
  let run = path { move (0mm, 0mm) line to (-width, ...) ... }
  export run
}

panel body = path {
  move (0mm, 0mm)
  line to (L, 0mm)
  line to (L, H)
  line to (0mm, H)
  follow seam.run            # continues from the current point
  close
}
```

- `follow <path>` appends an open path, moved so that it starts at the current point and
  turned by `rotate <angle>` if given; `follow <path> mirrored` reflects it first;
  `reversed` runs it backwards.
- Named segments of the followed path become edges of the panel, as `instance.label`.
- A fragment may carry kinds on its segments, so a parent can take a crease run from it.
- This also lets Level 0 hold a sub-die that is not a closed outline: a design may
  consist of exported paths only.

### 4. Strings in several languages (523 templates)

Wherever a label, title, description or message string is allowed, a string may carry
translations.

```text
param L: length = 300mm in 80mm..1200mm "Inner length" { ko: "내측 길이", ja: "内寸長さ" }
meta { title: "Regular slotted container" { ko: "..." } }
```

- The plain string is the base text; the block maps language tags (BCP 47) to texts.
- Alternative for libraries that keep their texts elsewhere: `label_key: "param.inner_length"`
  as an attribute, with the table outside the language.
- Enum values get labels the same way: `enum(tuck "Tuck end", tear "Tear open")`.

### 5. Parameter roles, groups and visibility (466 templates)

```text
param L: length = 300mm "Inner length" { role: length, group: "Main" }
param tuck_depth: length = 15mm "Tuck depth" { show_when: closure == tuck, group: "Closure" }
output blank_width = bounds().width "Blank width"
```

- `role`: `length`, `width`, `height`, `caliper`, or none. A tool uses it to offer the
  three main dimensions first and to link them across designs.
- `group`, `show_when`, `step` (the increment a user interface offers): hints for tools.
  They never change evaluation: a hidden parameter still has its value.
- `output` declares a derived value a tool shows read-only. Reserved word: `output`.

### 6. Choosing a component by an option (56 templates) and reading defaults (66)

```text
use top: (if closure == tuck then tuck_closure(W) else flap_pair(W / 2)) on back.top
let d = tuck_closure.defaults.tuck_depth
```

- A component call may appear in an `if ... then ... else` expression in a `use`. All
  alternatives MUST attach the same way (all `on`, or all `at`).
- Exported names that exist in only some alternatives follow the rule for names declared
  in an `if` branch (2.6).
- `<component>.defaults.<parameter>` is the default of a component parameter, when it
  has one that does not depend on other parameters.

### 7. Process defaults for dashed kinds (46 templates)

```text
process { perf_cut: 3mm  perf_tie: 2mm  perf_crease_cut: 4mm  perf_crease_crease: 4mm }
```

`perf` and `perf_crease` without lengths take the process values; with neither, E204 as
in 0.2. This keeps 0.2's rule that the language invents no lengths.

### 8. Folding defaults and position selectors (157 templates)

```text
folding erect {
  defaults { crease: 90deg  score: 90deg  perf_crease: -90deg  half_cut: -90deg  perf: 0deg }
  step { fold all to defaults }
  step { fold glue_flap to 180deg }
}
```

- `defaults` gives the angle a hinge takes by its kind; `fold all to defaults` applies
  it to every hinge not folded otherwise. A processor that derives further angles (a
  glue flap folded flat, a closed loop) still marks them as derived (9.2).
- For designs imported into the solved profile, where names are generated:
  `panel_at(<point>)` and `hinge_at(<point>)` select the panel or hinge at a position on
  the blank, so that a saved folding survives a re-import.

### 9. Lookup tables (25 templates)

```text
table allowance by grade {
  e_flute:  { length: 2mm, width: 2mm, height: 4mm }
  b_flute:  { length: 3mm, width: 3mm, height: 6mm }
}
let wall_l = L + allowance[grade].length
```

A constant table indexed by an enumerated value. Reserved word: `table`.

### 10. Dimension lines and grain mark (42 / 9 templates)

```text
dimension d_length = front.bottom.start to front.bottom.end { offset: -12mm, label: "L" }
draw grain_mark flute_dir in front = path { move (20mm, 20mm) line to (20mm, 60mm) }
```

- `dimension` records an authored dimension: two points, an offset, a label. Class
  `annotation`. Automatic dimensioning stays with tools. Reserved word: `dimension`.
- `grain_mark`: a print-class kind for a drawn grain or flute direction symbol. A piece
  may also state `grain_axis: x | y` for the part axis that must follow the board grain,
  which is what a layout tool needs from a design.

### 11. Piece count and pieces at an angle (4 templates)

```text
piece divider "Divider" of board { count: n ... }
fit divider crosses long_divider { at: slot[i], angle: 90deg }
```

- `count` on a piece: the set holds that many identical blanks; in a folding they are
  `divider[0]`, `divider[1]`, ...
- Fit relation `crosses`: two pieces stand at an angle and pass through each other's
  slots. Verified with the slot-join rules (9.6).

### 12. A built-in rule: a crease does not cross a cut

A drawn line of a folding kind that crosses a `cut` line, other than by ending on it, is
reported (new warning). The surveyed library enforces this on every template.

## Not language: migration tooling

- **To Level 0, automatically.** Recover panels and hinges from typed lines at one
  parameter set and write the solved profile. Works for about nine in ten templates
  today; fragments (3) cover most of the rest.
- **To Level 1, assisted.** Rewrite the construction panel-first. Feasible in tiers: the
  all-rectangular templates first, then path panels with fillets (2), then composites
  with mirror (1) and fragments (3).
- **Equivalence test.** A migrated template is accepted when its resolved dieline
  matches the original drawing within tolerance at the default values and for every
  value of every option and switch. A library SHOULD run this for every template; it is
  the counterpart of "every option generates".

## Stays outside the language

Catalogue data (classification, related designs, thumbnails, health flags), sheet layout
and nesting, automatic dimension placement, the board and paper catalogue itself, 3D
meshes and textures, and the classification of imported drawings.

## Order of work

| Step | Content | Unlocks |
|---|---|---|
| 0.3a | Fillet (2), process defaults (7), strings in several languages (4), parameter roles (5) | The non-composite templates; all labels |
| 0.3b | Mirror (1), outline fragments (3), component choice (6) | The composites |
| 0.3c | Folding defaults (8), tables (9), dimensions and grain mark (10), piece count and `crosses` (11), crease-cut rule (12) | The rest |

## Open questions

1. Should `follow` be allowed to change the kind of the followed segments?
2. Is `mirror` of a group enough, or is a `mirror` of a single panel needed as well?
3. Language tags: free BCP 47, or a fixed list per library?
4. Does `show_when` belong in the language, or in a separate presentation file?
