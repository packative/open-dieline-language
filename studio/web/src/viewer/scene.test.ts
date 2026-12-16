// A custom kind (6.5) has a layer of its own, as in the DXF export; it is not drawn as a cut.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { GeometryLayer } from "./GeometryLayer";
import { describe, expect, it } from "vitest";
import type { Kind, Resolved, Segment } from "../odl/types";
import { LAYERS, customStyle, inLegendOrder, styleOf } from "./lineStyle";
import { buildScene } from "./scene";

function rect(x0: number, y0: number, x1: number, y1: number): Segment[] {
  const p: [number, number][] = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  return p.map((from, i) => ({ type: "line", from, to: p[(i + 1) % 4] }));
}

/** A base and a wall, hinged along y = 60 by a line of `kind`. */
function tray(kind: Kind): Resolved {
  return {
    valid: true,
    diagnostics: [],
    pieces: [
      {
        name: "tray",
        panels: [
          { name: "base", outline: rect(0, 0, 100, 60) },
          { name: "wall", outline: rect(0, 60, 100, 90) },
        ],
        hinges: [
          {
            name: "wall",
            panels: ["base", "wall"],
            kind,
            segments: [{ type: "line", from: [0, 60], to: [100, 60] }],
          },
        ],
      },
    ],
  };
}

describe("custom kinds in the preview", () => {
  const scene = buildScene(tray({ name: "x_v_groove", class: "tooling", args: { action: "partial" } }));

  it("draws a custom kind on a layer of its own", () => {
    const layers = scene.primitives.map((p) => p.layer);
    expect(layers.filter((l) => l === "x_v_groove")).toHaveLength(1);
    expect(layers.filter((l) => l === "cut")).toHaveLength(6);
  });

  it("gives it a style that differs from the cut", () => {
    const style = styleOf("x_v_groove", scene.custom);
    expect(style.label).toBe("V groove");
    expect(style.stroke).toBe("var(--line-custom)");
    expect(style.stroke).not.toBe(LAYERS.cut.stroke);
    expect(style.dash).not.toEqual(LAYERS.cut.dash);
  });

  it("counts a custom kind on a hinge as a folding line", () => {
    expect(styleOf("x_v_groove", scene.custom).fold).toBe(true);
    expect(customStyle("x_wave_rule", { action: "cutting" }).fold).toBe(false);
    expect(customStyle("x_wave_rule", { action: "pressing", fold: true }).fold).toBe(true);
  });

  it("draws a custom kind by what its tool does", () => {
    const dash = (action?: string) => customStyle("x_rule", { action }).dash.join(" ");
    expect(dash("cutting")).toBe("");
    expect(new Set([dash("cutting"), dash("partial"), dash("pressing"), dash("none")]).size).toBe(4);
    expect(dash(undefined)).toBe(dash("none"));
  });

  it("lists custom kinds after the tooling kinds", () => {
    expect(inLegendOrder(["glue_area", "x_v_groove", "cut", "x_a", "text"])).toEqual([
      "cut",
      "x_a",
      "x_v_groove",
      "glue_area",
      "text",
    ]);
  });
});

describe("0.6 annotations", () => {
  it("keeps the anchor in the rotated and mirrored note's own frame", () => {
    const r = tray({ name: "crease" });
    r.odl = "0.6";
    r.pieces[0].texts = [
      { name: "note", at: [4, 19], string: "GLUE", rotate: 90, mirrored: true, valign: "top", anchor: "end" },
    ];
    const note = buildScene(r).primitives.find((p) => p.kind === "text");
    expect(note).toMatchObject({ at: [4, 19], anchor: "end", rotate: 90, mirrored: true, valign: "top" });
  });

  it.each([["bottom", "0"], ["middle", "0.5em"], ["top", "1em"]] as const)(
    "positions the %s anchor on the SVG baseline before transforming it",
    (valign, y) => {
      const r = tray({ name: "crease" });
      r.odl = "0.6";
      r.pieces[0].texts = [
        { name: "note", at: [4, 19], string: "GLUE", rotate: 90, mirrored: true, height: 3, valign },
      ];
      const markup = renderToStaticMarkup(createElement(GeometryLayer, {
        scene: buildScene(r), transform: { scale: 4, offsetX: 0, offsetY: 100 },
        hidden: new Set(), fill: false, names: false,
      }));
      expect(markup).toContain('transform="translate(16 24) rotate(-90) scale(-1 1)"');
      expect(markup).toContain('dominant-baseline="alphabetic"');
      expect(markup).toContain('font-size-adjust:cap-height 1');
      expect(markup).toContain(` y="${y}"`);
    },
  );

  it("formats the measurement once and leaves a literal label alone", () => {
    const r = tray({ name: "crease" });
    r.odl = "0.6";
    r.pieces[0].dimensions = [
      { name: "span", from: [0, 0], to: [25.4, 8], along: "x", unit: "in", decimals: 2 },
      { name: "half", from: [1, 0], to: [2.005, 0], decimals: 2 },
      { name: "height", from: [7, 0], to: [10, 12.5], along: "y", decimals: 0 },
      { name: "points", from: [0, 0], to: [25.4, 0], unit: "pt", decimals: 9 },
      { name: "literal", from: [0, 0], to: [3, 4], label: "L", decimals: 1 },
    ];
    const labels = () => buildScene(r).primitives.flatMap((p) => p.kind === "text" ? [p.text] : []);
    expect(labels()).toEqual(["1.00 in", "1.01", "13", "72.000000000 pt", "L"]);
    r.odl = "0.5";
    expect(labels().at(-1)).toBe("L 5");
  });
});
