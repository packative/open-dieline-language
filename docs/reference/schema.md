---
description: "The JSON Schema of the resolved dieline, the result of evaluating an ODL design, with a summary of its parts."
---

# Resolved Dieline Schema

Evaluating a design gives a resolved dieline: explicit geometry with no parameters or
expressions left. Its JSON form is described by `schema/odl-resolved.schema.json`
(JSON Schema 2020-12). Chapter [11](../spec/11-resolved-dieline.md) defines its meaning.

| Part | Content |
|---|---|
| `odl`, `design` | Language version, name, title, metadata, drawing settings, parameter values used |
| `valid` | `false` when any error was raised or any check failed |
| `materials` | Every attribute, defaults filled in |
| `pieces[]` | Panels (outline segments, holes), hinges, lines, nicks |
| `foldings[]` | Base panels, steps with fold angles, joins, fits |
| `process` | Every attribute |
| `diagnostics[]` | Code, severity, message, source position |

Lengths are millimetres, angles degrees, times seconds. The raw file is published at
`schema/odl-resolved.schema.json` on this site.

```json
--8<-- "schema/odl-resolved.schema.json"
```
