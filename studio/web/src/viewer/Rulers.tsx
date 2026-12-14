import type { ViewTransform } from "./viewTransform";
import { niceGridStep } from "./viewTransform";
import { RULER } from "./useViewport";

const CHAR = 5.6;
const CLEAR = 2;
const fits = (centre: number, text: string, end: number) => {
  const half = (text.length * CHAR) / 2;
  return centre - half >= RULER + CLEAR && centre + half <= end - CLEAR;
};
const format = new Intl.NumberFormat("en", { maximumFractionDigits: 6 });

/**
 * Screen-space rulers in millimetres. They count from `origin`, the drawing's top-left
 * corner: 0 at its left edge growing to the right, 0 at its top edge growing downwards.
 */
export function Rulers({
  transform: t,
  width,
  height,
  origin,
}: {
  transform: ViewTransform;
  width: number;
  height: number;
  origin: { x: number; y: number };
}) {
  const step = niceGridStep(t.scale);
  const xs: number[] = [];
  const ys: number[] = [];
  const xMin = (RULER - t.offsetX) / t.scale - origin.x;
  const xMax = (width - t.offsetX) / t.scale - origin.x;
  const yMin = origin.y - (t.offsetY - RULER) / t.scale;
  const yMax = origin.y - (t.offsetY - height) / t.scale;
  for (let i = Math.ceil(xMin / step); i * step <= xMax; i++) xs.push(i * step);
  for (let i = Math.ceil(yMin / step); i * step <= yMax; i++) ys.push(i * step);
  return (
    <g aria-hidden="true" pointerEvents="none" fontSize="10" fill="var(--muted-foreground)" className="tabular">
      <path d={`M0 0H${width}V${RULER}H${RULER}V${height}H0Z`} fill="var(--muted)" />
      <path d={`M${RULER} ${height}V${RULER}H${width}`} fill="none" stroke="var(--border)" />
      {xs.map((v) => {
        const x = t.offsetX + (v + origin.x) * t.scale;
        const label = format.format(v + 0);
        return (
          <g key={`x${v}`}>
            <path d={`M${x} 19v5`} stroke="var(--border-strong)" />
            {fits(x, label, width) && (
              <text x={x} y={13} textAnchor="middle">
                {label}
              </text>
            )}
          </g>
        );
      })}
      {ys.map((v) => {
        const y = t.offsetY - (origin.y - v) * t.scale;
        const label = format.format(v + 0);
        return (
          <g key={`y${v}`}>
            <path d={`M19 ${y}h5`} stroke="var(--border-strong)" />
            {fits(y, label, height) && (
              <text transform={`translate(13 ${y}) rotate(-90)`} textAnchor="middle">
                {label}
              </text>
            )}
          </g>
        );
      })}
      <rect width={RULER} height={RULER} fill="var(--muted)" />
      <text x={12} y={15} textAnchor="middle">
        mm
      </text>
    </g>
  );
}
