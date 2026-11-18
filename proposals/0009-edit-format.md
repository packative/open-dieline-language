# Proposal 0009: An edit format (target: 0.5)

Status: proposed.

## Motivation

An editor or an AI agent rarely writes a design from nothing. It changes one: make the
box 5 mm wider, add a hang hole, turn the top flap into a tuck. Sending the whole
program back for each change costs tokens, hides what changed, and lets an agent alter
lines it did not mean to touch. A format for the change itself makes edits small,
reviewable and safe to apply.

## Proposed additions

### 1. An edit document

A JSON document with a target version and a list of operations, applied in order, all
or none:

```text
{
  "odl_edit": "0.5",
  "design": "tuck_end",
  "edits": [
    { "op": "set_param", "name": "W", "default": "55mm" },
    { "op": "set_attr", "target": "front", "key": "role", "value": "display" },
    { "op": "replace", "target": "window", "source": "draw cut window in front = circle(18mm) at front.center" },
    { "op": "insert", "after": "window", "source": "draw cut hang_hole in header = circle(6mm) at header.center" },
    { "op": "remove", "target": "tear_line" },
    { "op": "rename", "target": "left", "to": "left_wall" }
  ]
}
```

| Operation | Effect |
|---|---|
| `set_param` | Changes the default, the range or the label of a parameter. |
| `set_attr` | Sets or removes one attribute of a named entity. |
| `replace` | Replaces the statement that declares the target with `source`, one statement. |
| `insert` | Adds one statement `before` or `after` a named statement, or at the `end` of a named block. |
| `remove` | Removes the statement that declares the target. |
| `rename` | Renames an entity and every reference to it. |

Targets are qualified names as in the solved profile (11.5): `piece.panel`,
`component.entity`, a folding, a step by its label.

### 2. Rules

- An edit that names a target that does not exist fails (E270) and nothing is applied.
- `source` is ODL text and must parse as one statement of the kind allowed at that place.
- `remove` fails when another statement refers to the target (E271), unless the edit
  list removes or replaces that statement too.
- Applying an edit document to a canonical program yields a canonical program.

### 3. The change report

A processor that applies an edit returns the resolved dieline and a `changes` object:
the names of entities added, removed and changed, where "changed" means its resolved
geometry or attributes differ. An entity that the edit neither names nor that depends on
a named one MUST NOT appear as changed; if it does, the processor reports W270, which
tells the author that the edit reached further than intended.

### Codes

| Code | Raised when |
|---|---|
| E270 | An edit names a target that does not exist, or its `source` is not one statement. |
| E271 | A removed entity is still referred to. |
| W270 | An entity outside the dependency closure of the edit changed. |

## Not proposed

- Edits by line number or text offset.
- Edits to a resolved dieline. The source program stays the single truth.

## Compatibility

A new, separate format. No program changes.

## Open questions

1. Should the edit document be JSON, or ODL-like text (`set W = 55mm`)?
2. How are statements without a name addressed (a `require`, a `check`)? By label text,
   or do they gain optional names?
