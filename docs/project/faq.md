---
description: "Short answers about ODL: what it is for, how it differs from DXF and CAD scripting, what works today, licensing, and how it relates to CAD systems."
---

# FAQ

## What Is ODL For?

For describing a packaging dieline as a program: what its panels are, how they connect,
which lines are cut or creased, and how it folds. Tools can then resize it, check it and
exchange it without losing the design intent.

## How Is It Different from DXF or CFF2?

DXF and CFF2 hold lines. ODL holds the reasons for the lines: parameters, panels, hinges
and their relations. A drawing file answers "where is this line"; an ODL program also
answers "why is it there, and what happens when the box gets wider". ODL does not
replace exchange formats on the shop floor; a processor exports to them.

## How Is It Different from Scripting a CAD System?

General CAD scripting is a programming language with a geometry library. ODL is a small
declarative language with packaging semantics built in. It always terminates, has no
I/O, and can be checked before anything is drawn.

## Can I Use It Today?

Yes. ODL 0.5 is released. The [Python package](../reference/syntax-checker.md) of this repository
checks the syntax of a program, evaluates it into the resolved dieline and writes DXF.
[ODL Studio](../reference/studio.md) shows the result next to the program.

## Does ODL Do Sheet Layout or 3D Rendering?

No. ODL is a language definition. It says what the dieline is and how it is meant to
fold. Layout, nesting, rendering and manufacturing output belong to the CAD system that
reads it.

## Which Line Types Does It Know?

Cut, crease, score, perforation, cut-crease, half cut and kiss cut, with
arguments such as cut and tie length, cut depth, rule thickness and bridges; glue areas; and custom kinds, so a special rule of
another system passes through unchanged. See [Line Kinds](../spec/06-line-kinds.md).

## Why Should an AI Agent Write ODL Instead of Coordinates?

A model is good at stating structure and bad at long chains of arithmetic. In ODL it
states panels, relations and expressions, and the processor computes the coordinates.
The result can be parsed, checked and repaired by name. See [For AI Agents](../agents/index.md).

## What Is the License?

Apache License 2.0, for the specification, the grammar, the schema and the tools.
Copyright PROVOTIVE CO., LTD.

## Who Maintains It?

[Packative](https://packative.com). Changes go through proposals in the open; see
[Contributing](contributing.md).

## Who Uses It?

[Packative CAD](https://packative.one/platform/cad) uses ODL for its dielines. To be
listed here, open an issue.

## Is the Name Used Elsewhere?

"ODL" and the `.odl` extension have other uses in software, none in packaging.
