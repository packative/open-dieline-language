---
description: "The solved profile, ODL with explicit coordinates only: the form a resolver writes for any program and an importer writes for a plain drawing."
---

# Solved Profile

The solved profile is ODL with explicit coordinates only: no parameters, no expressions,
no attached panels. It is what a processor writes when it resolves a program, and what an
importer writes for a drawing that has typed lines but no parameters. It is still valid
ODL, so one format covers both.

## What It Shows

- Panels as free `path` outlines in the piece frame, plain numbers in millimetres
- An explicit `hinge` between two panels that share an edge
- A hole and a perforated line drawn into panels
- A folding that names the hinge

## Program

Source: `examples/04-solved-profile.odl`

```odl
--8<-- "examples/04-solved-profile.odl"
```

The rules for the canonical form are in chapter [11.5](../spec/11-resolved-dieline.md).
