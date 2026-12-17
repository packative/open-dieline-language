---
description: "Landing page. What ODL is, a complete example with its flat layout, what the language covers, and where to go next."
hide:
  - navigation
---

<div class="odl-hero" markdown>

<p class="odl-eyebrow">Open Dieline Language · 0.5</p>

# Packaging dielines as code

<p class="odl-lead">Write a parametric carton by hand or with an AI agent. Change a dimension,
inspect the cuts and folds, and download the drawing as DXF.</p>

<a class="md-button md-button--primary" href="./playground/">Open playground</a>
[First dieline](get-started/first-dieline.md){ .md-button }
[For AI Agents](agents/index.md){ .md-button }

The playground runs in your browser. Your files stay on this device.
The first visit downloads the processor.

[Specification](reference/index.md) · [Install the processor](reference/syntax-checker.md) · [Examples](examples/index.md)
</div>

## A Complete Design

A sleeve with a window, a tear line and its folding. Change `L`, `W`, `H` or the board
and every panel follows.

```odl
--8<-- "examples/00-sleeve.odl"
```

<figure class="odl-figure" markdown>
![Flat layout of the sleeve: four walls in a row, a glue flap, a window in the front and a tear line in the back](assets/figures/example-00-flat.svg)
<figcaption>The flat blank this program describes. <span class="odl-legend-cut">Red</span>: cut.
<span class="odl-legend-crease">Blue, dashed</span>: crease. Orange: perforation. Drawn by an ODL
processor from this program.</figcaption>
</figure>

## What the Language Covers

<div class="odl-cards" markdown>

<div class="odl-card" markdown>
### Parameters
Typed inputs with units, ranges and defaults. Dependent sizes are expressions, so a
change of size or board needs no redrawing.
</div>

<div class="odl-card" markdown>
### Panels and Hinges
Panels attach edge to edge. One statement gives a panel its position, its crease and
its place in the fold graph.
</div>

<div class="odl-card" markdown>
### Line Kinds
Cut, crease, score, perforation, cut-crease, half cut and kiss cut, each with its own
arguments. Nicks, bridges, glue areas, annotation kinds and custom kinds.
</div>

<div class="odl-card" markdown>
### Folding
Steps, signed fold angles, and joins that state which faces end up together. A wrong
seam is a failed check.
</div>

<div class="odl-card" markdown>
### Verification
`require` on inputs, built-in geometry rules, `check` on results, and a code for every
error.
</div>

<div class="odl-card" markdown>
### One Format
Every program resolves to explicit geometry that is still valid ODL. Imported drawings
become programs too.
</div>

</div>

## Who It Is For

| You are | Start here |
|---|---|
| A structural designer or CAD developer | [Your First Dieline](get-started/first-dieline.md), then [Core Concepts](get-started/concepts.md) |
| Building a tool that reads or writes ODL | [Reference](reference/index.md) and the [Grammar](reference/grammar.md) |
| An AI agent, or building one | [For AI Agents](agents/index.md) and the [Spec Card](agents/spec-card.md) |
| Evaluating ODL as a format | [Design Rationale](project/design-rationale.md), [Known Issues](project/known-issues.md) |

## Status

ODL 0.5 is the current release. This repository holds the language: the specification, the grammar, the
schema of the result, the examples, a [Python package](reference/syntax-checker.md) with
the syntax checker and a reference processor that resolves a design and writes DXF, and
[ODL Studio](reference/studio.md), an editor with a preview.
Other processors are separate projects. The [Known Issues](project/known-issues.md) page lists the limits of
this version and what is proposed for the next one.

ODL is published by [Packative](https://packative.com) under the Apache License 2.0.
[Packative CAD](https://packative.one/platform/cad) uses ODL for its dielines.
