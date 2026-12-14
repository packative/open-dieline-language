// Screen mapping of the preview: screen = (offsetX + x * scale, offsetY - y * scale).
import type { BBox } from "./scene";

export type ViewTransform = { scale: number; offsetX: number; offsetY: number };

/** Fit a box into a viewport, centred. */
export function fitTransform(
  bbox: BBox,
  viewport: { width: number; height: number },
): ViewTransform {
  const w = bbox.x_max - bbox.x_min;
  const h = bbox.y_max - bbox.y_min;
  const scale = w > 0 && h > 0 ? Math.min(viewport.width / w, viewport.height / h) : 1;
  const cx = (bbox.x_min + bbox.x_max) / 2;
  const cy = (bbox.y_min + bbox.y_max) / 2;
  return {
    scale,
    offsetX: viewport.width / 2 - cx * scale,
    offsetY: viewport.height / 2 + cy * scale,
  };
}

/** Zoom by `factor` keeping the world point under `cursor` in place. */
export function zoomAtCursor(
  t: ViewTransform,
  factor: number,
  cursor: { x: number; y: number },
): ViewTransform {
  return {
    scale: t.scale * factor,
    offsetX: cursor.x - (cursor.x - t.offsetX) * factor,
    offsetY: cursor.y - (cursor.y - t.offsetY) * factor,
  };
}

/** A 1/2/5 ruler step that keeps labels about 50 px apart. */
export function niceGridStep(pxPerMm: number): number {
  const raw = 50 / pxPerMm;
  const base = Math.pow(10, Math.floor(Math.log10(raw)));
  const fraction = raw / base;
  const nice = fraction < 1.5 ? 1 : fraction < 3.5 ? 2 : fraction < 7.5 ? 5 : 10;
  return nice * base;
}

export function screenToWorld(x: number, y: number, t: ViewTransform) {
  return { x: (x - t.offsetX) / t.scale, y: (t.offsetY - y) / t.scale };
}
