---
description: "The draw statement for windows, holes, notches, slits and tear lines; text; loops; conditions; reusable components placed on an edge or at a point, the frame of a placed instance, and designs used as components."
---

# 7. Linework, text, components and control flow

## 7.1 Drawing lines

```
draw = "draw" kind name [ "in" panel ] "=" shape [ "at" point [ "rotate" angle ] [ "mirrored" ] ] [ attributes ]
```

`draw` adds linework that is not a panel outline: windows, holes, slits, tear lines,
relief scores and annotations.

```odl
draw cut window in front = rect(48mm, 48mm, round: 5mm, origin: center) at front.center
draw cut hang_hole in header = slot(32mm, 8mm) at header.center
draw perf(cut: 3mm, tie: 1mm) tear_line in front = path {
  move (0mm, 95mm)
  line to (front.width, 95mm)
}
```

- With `in`, the shape and `at` are read in that panel's frame (5.1) and the line belongs
  to that panel. It moves with the panel when the blank folds.
- Without `in`, the shape is read in the piece frame and belongs to the piece.
- `at` moves the shape's origin to the point; `rotate` turns it about its origin first,
  and `mirrored` reflects it about its own y axis before that.

**Closed cut shapes remove material.** A closed shape drawn with `cut` is subtracted from
the panel named by `in`, or from every panel of the piece it overlaps when there is no
`in`. Inside a panel it makes a hole; across the outline it makes a notch. The part of the
shape that lies outside the panel is discarded. A shape that cuts a panel into two
separate regions is an error (E306). A closed cut that removes nothing is dropped with a
warning (W310). A hole stays a named line of its panel; a notch becomes part of the
outline, and its name is not carried into the resolved dieline.

The cut is applied where the statement stands. Statements after it see the panel with
the hole or notch; statements before it saw the panel without. An edge that a notch
interrupts keeps its name and its extent (5.8). A cut MUST NOT remove any part of a
hinge (E304): cut the notch beside the hinge, or shorten the hinge with `from ... to`.

**Open cut paths are slits.** They do not remove material and MUST stay inside the panel
(E311).

Other kinds are drawn as given and do not change any outline.

A drawn line has `.length`, `.start`, `.end` and `.kind`, and a closed one `.area`.

## 7.2 Text and dimensions

```
text = "text" name [ "in" panel ] "=" string [ "at" point [ "rotate" angle ] [ "mirrored" ] ] [ attributes ]
```

```odl
text glue_note in glue_flap = "GLUE" at glue_flap.center { height: 3mm }
```

`text` puts a note on the drawing: a panel name, a glue instruction, a part number. It
is of class `annotation` (6.3) and is never tooled.

| Key | Type | Default | Meaning |
|---|---|---|---|
| `height` | length | `3mm` | Height of the capital letters. |
| `anchor` | `center`, `start`, `end` | `center` | Position of the anchor along the reading direction. |
| `valign` | `bottom`, `middle`, `top` | by tool | Height of the anchor in the text frame. |
| `face` | `inside`, `outside` | the drawn side | The face the note belongs to. |

The vertical anchor is measured in the text frame from the baseline to
the top of a capital letter. `bottom` places the baseline at the given
point, `middle` places half the capital height there and `top` places the
full capital height there. Accents and descenders do not move the anchor.
The processor MUST apply both anchors before reflecting, rotating or
placing the text. With no `valign`, the tool chooses the vertical placement.

A note can stay centred across an 8 mm flap while the flap length changes.

```odl
odl 0.6
design tab {
  param W: length = 25.4mm
  panel flap = rect(8mm, W)
  text note = "GLUE" at (4mm, W / 2) rotate 90deg {
    height: 3mm, anchor: center, valign: middle
  }
  dimension span = (0mm, 0mm) to (0mm, W) {
    offset: 5mm, unit: "in", decimals: 2
  }
}
```

The dimension reads `1.00 in` at the default and `1.50 in` at `W = 38.1mm`.

```
dimension = "dimension" name "=" point "to" point [ attributes ]
```

```odl
dimension d_length = front.bottom.start to front.bottom.end { offset: -12mm, label: "L" }
```

`dimension` records a dimension the designer wants on the drawing: the distance between
two points. It is of class `annotation`. How the dimension line is drawn is left to the
tool, and so is automatic dimensioning of a whole drawing.

| Key | Type | Default | Meaning |
|---|---|---|---|
| `offset` | length | by tool | Distance of the dimension line from the measured line, positive to its left. |
| `label` | string | the measured value | The complete label, including any translations. |
| `along` | `x`, `y`, `direct` | `direct` | Measure along one axis of the piece frame, or point to point. |
| `unit` | string | by tool | Display in `"mm"`, `"cm"`, `"m"`, `"in"` or `"pt"` (1.3). |
| `decimals` | integer in `0..9` | by tool | Exact number of fractional digits. |

A tool MUST use a supplied `label` as the complete text, even when the
label is empty. It MUST still validate the other attributes. For automatic
labels, measure the distance between the resolved endpoints according to
`along`. Convert it to the requested unit before rounding. A supplied
`unit` adds a space and the unit to the number. With `decimals` alone,
display only the number in millimetres.

When `decimals` is present, round once to the nearest value at that
decimal place, rounding exact halves up. Use a decimal point and retain
trailing zeros. At zero places omit the point. Without `decimals` the tool
chooses the number format. With neither setting the tool chooses the whole
presentation. The formatting MUST leave all geometry and measured values
unchanged.

Invalid types, vertical alignment words and unit strings are E203. A
digit count outside the allowed range is E210. An untranslated unit string
is required because the same scale applies in every language.

## 7.3 Loops

```
for = "for" NAME "in" ( expr ".." expr | list ) "{" { geometry-statement } "}"
```

```odl
for i in 0..vents - 1 {
  draw cut vent[i] in back = circle(6mm) at back.center + ((i - (vents - 1) / 2) * 12mm, 0mm)
}
```

**Over a range.** Both bounds are integers and inclusive. The body runs once per value,
in order; when the upper bound is below the lower bound it does not run. Bounds are
evaluated once, before the first pass.

**Over a list.** The body runs once per item, in order. The items are usually panels, so
that the same flap or feature is put on several of them:

```odl
for w in [front, right, back, left] {
  panel top[w]: flap = extend(W / 2, inset: 3mm) on w.top
  panel bottom[w]: flap = extend(W / 2, inset: 3mm) on w.bottom
}
```

This declares `top[front]`, `top[right]`, ... and `top` as the list of all four. A list
may also hold numbers, lengths, points or tuples of values for the body to use.

A processor MAY refuse loops of more than 10 000 passes (E240). Entities declared in a
loop body MUST carry an index (2.7) that is different in each pass (E242): the loop
variable, or an expression of it. A `let` is local to the body and needs none.

## 7.4 Conditions

```
if = "if" expr "{" { geometry-statement | piece } "}" [ "else" ( if | "{" { geometry-statement | piece } "}" ) ]
```

```odl
if opening == tear {
  draw perf(cut: 3mm, tie: 1mm) tear_line in front = path { move (0mm, 95mm) line to (L, 95mm) }
}
```

The condition is a `bool`. Only the taken branch is evaluated. Because the fold graph may
change with a condition, a folding that names a panel which does not exist for the
current parameter values skips that panel with a warning (W410) instead of failing. A
folding can also choose statements itself, with `if` inside the folding or a step (9).

Two more places take a condition. A block directly in a design may hold `piece` blocks,
so that an option adds or removes a blank (2.5). A `path` may hold `if` and `for` blocks
of segments, so that an option adds or removes part of an outline (5.5).

## 7.5 Components

A component is a reusable group of panels and linework with its own parameters.

```
component = "component" NAME "(" [ parameters ] ")" [ "on" NAME ] "{" { geometry-statement | export } "}"
export    = "export" NAME { "," NAME }
use       = "use" name ":" call [ "on" edge [ "from" a "to" b ] [ "mirrored" ] | "at" point [ "rotate" angle ] [ "mirrored" ] ] [ attributes ]
```

```odl
component tuck_closure(depth: length, tuck_depth: length = 15mm, corner: length = 3mm) on edge {
  panel lid: closure = extend(depth) on edge
  panel tuck: tuck = extend(tuck_depth, inset: 0.5mm, round: corner) on lid.outer
  export lid, tuck
}
```

```odl
use top: tuck_closure(W, tuck_depth: 14mm) on back.top
```

- A component parameter has a type and may have a default. Parameters without a default
  MUST be supplied by `use` (E204). Besides the parameter types of 3.1, a component
  parameter may be a `point`, a `panel`, an `edge` or a `material`, so that a design can
  hand a component what it is to work on.
- **Edge components.** A component with `on <name>` in its header attaches to an edge.
  The name stands for that edge inside the body. It is used with `use ... on <edge>`,
  and `from ... to` narrows it to a part of the edge (5.3); inside the body the name
  then stands for that part, so `edge.length` is the length of the part.
- **Free components.** A component without `on` in its header is placed with
  `use ... at <point>`, or with neither when it only works on what it is passed.

    ```odl
    component euro_hole(target: panel, width: length = 32mm) {
      draw cut hole in target = slot(width, 8mm) at target.center + (0mm, 4mm)
      draw cut top_notch in target = circle(8mm) at target.center + (0mm, 8mm)
      export hole
    }
    ```

    ```odl
    use hang: euro_hole(header)
    ```

- **The instance frame.** The body of a free instance is evaluated in the **instance
  frame**: the piece frame moved to `at` and turned by `rotate` (5.1). Coordinates and
  angles, the directional selectors `top`, `bottom`, `left` and `right` (5.8), `width`
  and `height`, and the hinge direction of 5.3, and with it `start`, `end`, `@`,
  `from ... to` and the order of value pairs in `extend`, are taken in that frame. A
  selector that names an entity outside the body (a panel, an edge or a point passed as
  an argument) denotes the same place on the blank and is read in the instance frame.
  So a component reads the same however it is placed: what it calls `top` is its own
  top.

    ```odl
    component flapped(w: length = 100mm, h: length = 50mm) {
      panel a = rect(w, h)
      panel b = extend(20mm) on a.top
      export a, b
    }
    ```

    ```odl
    use r: flapped() at (0mm, 0mm) rotate 90deg
    ```

    `r.b` hangs from the long side of `r.a`, the instance's top, which faces left on the
    blank. An instance inside the body of another is placed in that instance's frame.

    Edge components have no instance frame: the hinge frame already makes them
    independent of the direction of the edge, and their bodies SHOULD use the names of
    `extend` (`base`, `outer`, `side_a`, `side_b`) rather than the directional
    selectors.
- **Mirrored instances.** `use ... on <edge> mirrored` reflects the instance about the
  line perpendicular to the edge through the middle of the edge, or of the part given by
  `from ... to`, so a component drawn for one end serves the other. The rules of
  attachment (5.3) are checked on the reflected instance. With `use ... at <point>
  mirrored`, the body is evaluated as if the instance were not mirrored; its result is
  reflected about its own y axis, then turned by `rotate` and moved to `at`. A reflected
  instance therefore keeps the order of pairs its body was written with. `rotate 180deg
  mirrored` turns the body upside down without exchanging left and right, which is how
  the upper half of a wall is placed from the same component as the lower half (5.13).
  The rules for pairs and faces are those of 5.11.
- **Choosing a component.** The call may be a conditional expression:

    ```odl
    use top: (if closure == tuck then tuck_closure(W) else flap_pair(W / 2)) on back.top
    ```

    All alternatives MUST be placed the same way (E243). An exported name that only some
    alternatives have exists only when one of those is chosen (2.6).
- **Outline fragments.** A component may export a path it holds in a `let`. A design
  closes one of its outlines with it by `follow` (5.5). Such a component need not
  declare any panel:

    ```odl
    component glue_run(width: length, lean: angle = 15deg) {
      let run = path {
        move (0mm, 0mm)
        line to (-width, -width * tan(lean)) as upper
        line to (-width, -60mm + width * tan(lean)) as edge
        line to (0mm, -60mm) as lower
      }
      export run
    }
    ```

- The body sees only its parameters and its own declarations. It cannot read
  parameters, materials or panels of the design; pass what it needs. `require` in a
  body checks its parameters.
- `export` lists the entities that are visible from outside, as `<instance>.<name>`:
  `top.lid`, `top.tuck`, `top.lid.outer`. Everything else is private.
- A component MAY use other components. Use MUST NOT be recursive (E241).
- Entities created by an instance belong to the piece of the edge or panel it works on,
  or of the `use` statement.
- **A design used as a component.** A design of an imported file (2.1) may be called
  like a free component:

    ```odl
    use t: trays.tray(L: 300mm, W: 200mm)
    ```

    - The parameters of the instance are the design's parameters, in declaration order,
      with their defaults. An argument outside a parameter's range is E201, as an override
      of the design would be. A parameter with `drawn at` is drawn as in the design (3.3):
      the body sees the drawn value, and W201 names the parameter as
      `<instance>.<parameter>`. Labels, groups and other parameter attributes do not apply.
    - Each `material` of the design is a parameter of type `material` with the same name;
      its default is the material as the design declares it.
    - The body is the design's geometry statements, `let`, `table`, `require` and `check`.
      `meta`, `drawing`, `process`, `output` and `folding` are not used.
    - The design MUST NOT declare a `piece` or a `wrap` (E205): its geometry is the
      implicit piece, which becomes part of the piece the instance stands in. A design
      with `free` or `relate` (8.4) is not a component either (E205).
    - Every entity the design declares is exported, as `<instance>.<name>`. A design has
      no `export` statement.
    - Use MUST NOT be recursive (E241), and `<design>.defaults.<parameter>` (3.9)
      applies.

Components are the unit of reuse for closures, locks, handles and inserts. A design
used as a component is the unit for a catalogue item that other designs contain: a tray
that is sold on its own and is also the base of a two-piece box.
