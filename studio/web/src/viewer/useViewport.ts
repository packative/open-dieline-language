// Pan with a drag, zoom with the wheel around the cursor, fit on demand. The view is
// kept while the drawing changes gradually (an edit, a parameter) and refitted when its
// size jumps (another program).
import { useEffect, useLayoutEffect, useMemo, useRef, useState, type SVGProps } from "react";
import type { BBox } from "./scene";
import { fitTransform, zoomAtCursor, type ViewTransform } from "./viewTransform";

export const RULER = 24;
const PADDING = { left: RULER + 32, right: 32, top: RULER + 56, bottom: 72 };

export function useViewport(bbox: BBox) {
  const viewport = useRef<HTMLDivElement>(null);
  const svg = useRef<SVGSVGElement>(null);
  const [size, setSize] = useState({ width: 800, height: 600 });
  const { x_min, y_min, x_max, y_max } = bbox;
  const fit = useMemo(() => {
    const t = fitTransform(
      { x_min, y_min, x_max, y_max },
      {
        width: Math.max(1, size.width - PADDING.left - PADDING.right),
        height: Math.max(1, size.height - PADDING.top - PADDING.bottom),
      },
    );
    return { ...t, offsetX: t.offsetX + PADDING.left, offsetY: t.offsetY + PADDING.top };
  }, [x_min, y_min, x_max, y_max, size.width, size.height]);
  const [userView, setUserView] = useState<ViewTransform | null>(null);
  const view = userView ?? fit;
  const viewRef = useRef(view);
  viewRef.current = view;
  const fitRef = useRef(fit);
  fitRef.current = fit;

  const width = x_max - x_min;
  const height = y_max - y_min;
  const previous = useRef({ width, height });
  useLayoutEffect(() => {
    const p = previous.current;
    previous.current = { width, height };
    if (Math.abs(width - p.width) > p.width * 0.5 || Math.abs(height - p.height) > p.height * 0.5)
      setUserView(null);
  }, [width, height]);

  useLayoutEffect(() => {
    const node = viewport.current;
    if (!node) return;
    const measure = () => {
      const r = node.getBoundingClientRect();
      if (r.width > 0 && r.height > 0)
        setSize((s) => (s.width === r.width && s.height === r.height ? s : { width: r.width, height: r.height }));
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  function zoom(factor: number, cursor = { x: size.width / 2, y: size.height / 2 }) {
    const current = viewRef.current;
    const base = fitRef.current;
    const scale = Math.max(base.scale * 0.05, Math.min(base.scale * 100, current.scale * factor));
    const t = zoomAtCursor(current, scale / current.scale, cursor);
    viewRef.current = t;
    setUserView(t);
  }
  const zoomRef = useRef(zoom);
  zoomRef.current = zoom;

  useEffect(() => {
    const node = svg.current;
    if (!node) return;
    const wheel = (event: WheelEvent) => {
      event.preventDefault();
      const r = node.getBoundingClientRect();
      const delta = event.deltaY * (event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? r.height : 1);
      zoomRef.current(Math.exp(-Math.max(-500, Math.min(500, delta)) * 0.002), {
        x: event.clientX - r.left,
        y: event.clientY - r.top,
      });
    };
    node.addEventListener("wheel", wheel, { passive: false });
    return () => node.removeEventListener("wheel", wheel);
  }, []);

  const drag = useRef<{ id: number; x: number; y: number; view: ViewTransform } | null>(null);
  const [panning, setPanning] = useState(false);
  const svgProps: SVGProps<SVGSVGElement> = {
    style: { touchAction: "none", cursor: panning ? "grabbing" : "grab" },
    onPointerDown: (e) => {
      if (e.button !== 0 || drag.current) return;
      drag.current = { id: e.pointerId, x: e.clientX, y: e.clientY, view };
      e.currentTarget.setPointerCapture?.(e.pointerId);
      setPanning(true);
    },
    onPointerMove: (e) => {
      const start = drag.current;
      if (!start || start.id !== e.pointerId) return;
      const t = {
        ...start.view,
        offsetX: start.view.offsetX + e.clientX - start.x,
        offsetY: start.view.offsetY + e.clientY - start.y,
      };
      viewRef.current = t;
      setUserView(t);
    },
    onPointerUp: (e) => {
      if (drag.current?.id !== e.pointerId) return;
      drag.current = null;
      setPanning(false);
    },
    onPointerCancel: () => {
      drag.current = null;
      setPanning(false);
    },
  };
  return {
    viewport,
    svg,
    size,
    view,
    zoom,
    reset: () => setUserView(null),
    svgProps,
    zoomPercent: Math.round((view.scale / fit.scale) * 100),
  };
}
