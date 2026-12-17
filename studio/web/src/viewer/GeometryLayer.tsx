import { memo } from "react";
import type { Segment } from "../odl/types";
import { styleOf, type Layer } from "./lineStyle";
import type { Scene } from "./scene";
import type { ViewTransform } from "./viewTransform";

/** SVG path data of one segment in world coordinates (drawn inside a y-flipped group). */
export function segPath(s: Segment, move = true): string {
  const m = move ? `M${s.from[0]} ${s.from[1]}` : "";
  if (s.type === "line") return `${m}L${s.to[0]} ${s.to[1]}`;
  if (s.type === "bezier")
    return `${m}C${s.c1[0]} ${s.c1[1]} ${s.c2[0]} ${s.c2[1]} ${s.to[0]} ${s.to[1]}`;
  const r = Math.hypot(s.from[0] - s.center[0], s.from[1] - s.center[1]);
  const a0 = Math.atan2(s.from[1] - s.center[1], s.from[0] - s.center[0]);
  const a1 = Math.atan2(s.to[1] - s.center[1], s.to[0] - s.center[0]);
  let sweep = s.ccw ? a1 - a0 : a0 - a1;
  while (sweep <= 1e-9) sweep += 2 * Math.PI;
  const flag = s.ccw ? 1 : 0;
  if (sweep >= 2 * Math.PI - 1e-6) {
    // A full circle: two half arcs.
    const mid = [2 * s.center[0] - s.from[0], 2 * s.center[1] - s.from[1]];
    return `${m}A${r} ${r} 0 1 ${flag} ${mid[0]} ${mid[1]}A${r} ${r} 0 1 ${flag} ${s.to[0]} ${s.to[1]}`;
  }
  return `${m}A${r} ${r} 0 ${sweep > Math.PI ? 1 : 0} ${flag} ${s.to[0]} ${s.to[1]}`;
}

function loopPath(segs: Segment[]): string {
  return segs.map((s, i) => segPath(s, i === 0)).join("") + "Z";
}

/** Memoised: panning re-renders only the transform attributes, never the scene build. */
export const GeometryLayer = memo(function GeometryLayer({
  scene,
  transform: t,
  hidden,
  fill,
  names,
  highlight,
}: {
  scene: Scene;
  transform: ViewTransform;
  hidden: Set<Layer>;
  fill: boolean;
  names: boolean;
  highlight?: string | null;
}) {
  const world = `translate(${t.offsetX} ${t.offsetY}) scale(${t.scale} ${-t.scale})`;
  const layers = [...new Set(scene.primitives.map((p) => p.layer))].filter((l) => !hidden.has(l));
  return (
    <g pointerEvents="none">
      {fill && (
        <g transform={world} fill="var(--panel-fill)" fillRule="evenodd" stroke="none">
          {scene.panels.map((p) => (
            <path
              key={p.name}
              d={loopPath(p.outline) + p.holes.map(loopPath).join("")}
              fill={highlight === p.name ? "var(--surface-selected-hover)" : undefined}
            />
          ))}
        </g>
      )}
      {layers.map((layer) => {
        const style = styleOf(layer, scene.custom);
        const segs = scene.primitives.filter((p) => p.layer === layer && p.kind === "seg");
        return (
          <g key={layer} data-layer={layer} transform={world} stroke={style.stroke} fill="none">
            {segs.map(
              (p, i) =>
                p.kind === "seg" && (
                  <path
                    key={i}
                    d={segPath(p.seg)}
                    strokeWidth={style.width / t.scale}
                    strokeDasharray={style.dash.map((n) => n / t.scale).join(" ")}
                    strokeLinecap="round"
                  />
                ),
            )}
          </g>
        );
      })}
      {/* Text stays outside the flipped group so glyphs remain upright. */}
      {scene.primitives.map(
        (p, i) =>
          p.kind === "text" &&
          !hidden.has(p.layer) && (
            <text
              key={`t${i}`}
              transform={`translate(${t.offsetX + p.at[0] * t.scale} ${t.offsetY - p.at[1] * t.scale}) rotate(${-p.rotate})${p.mirrored ? " scale(-1 1)" : ""}`}
              fontSize={p.valign ? p.height * t.scale : p.layer === "dimension" ? 11 : Math.max(9, p.height * t.scale)}
              style={p.valign ? { fontSizeAdjust: "cap-height 1" } : undefined}
              y={p.valign === "middle" ? "0.5em" : p.valign === "top" ? "1em" : 0}
              fill={styleOf(p.layer, scene.custom).stroke}
              textAnchor={p.anchor}
              dominantBaseline={p.valign ? "alphabetic" : "central"}
            >
              {p.text}
            </text>
          ),
      )}
      {names &&
        scene.panels.map((p) => {
          // The full name where it fits, else its last part, else nothing.
          const room = p.size[0] * t.scale - 8;
          const short = p.name.split(".").filter((x) => x !== "turn_in").pop() ?? p.name;
          const label = p.name.length * 6.2 <= room ? p.name : short.length * 6.2 <= room ? short : null;
          if (!label || p.size[1] * t.scale < 16) return null;
          return (
          <text
            key={`n${p.name}`}
            x={t.offsetX + p.label[0] * t.scale}
            y={t.offsetY - p.label[1] * t.scale}
            fontSize={11}
            fontWeight={500}
            fill="var(--primary)"
            textAnchor="middle"
            dominantBaseline="central"
          >
            {label}
          </text>
          );
        })}
    </g>
  );
});
