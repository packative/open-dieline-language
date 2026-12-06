import { useMemo, useState } from "react";
import type { Resolved } from "../odl/types";
import { GeometryLayer } from "./GeometryLayer";
import { styleOf, type Layer } from "./lineStyle";
import { LineTypeLegend, type Preset } from "./LineTypeLegend";
import { Rulers } from "./Rulers";
import { buildScene } from "./scene";
import { useViewport } from "./useViewport";
import { ZoomBar } from "./ZoomBar";

const DEFAULT_HIDDEN: Layer[] = ["construction"];

/** The resolved dieline of chapter 11, drawn with pan, zoom, rulers and line-type toggles. */
export function DielineViewer({ resolved }: { resolved: Resolved }) {
  const scene = useMemo(() => buildScene(resolved), [resolved]);
  const [hidden, setHidden] = useState<Set<Layer>>(new Set(DEFAULT_HIDDEN));
  const [fill, setFill] = useState(true);
  const [names, setNames] = useState(false);
  const vp = useViewport(scene.bbox);
  const present = useMemo(() => [...new Set(scene.primitives.map((p) => p.layer))], [scene]);

  const toggle = (layer: Layer) =>
    setHidden((h) => {
      const next = new Set(h);
      if (next.has(layer)) next.delete(layer);
      else next.add(layer);
      return next;
    });
  const preset = (p: Preset) =>
    setHidden(
      new Set(
        p === "all"
          ? []
          : present.filter((l) => l !== "cut" && !(p === "folds" && styleOf(l, scene.custom).fold)),
      ),
    );

  const empty = scene.primitives.length === 0;
  return (
    <div className="viewer">
      <div className="viewer-toolbar">
        <LineTypeLegend present={present} custom={scene.custom} hidden={hidden} onToggle={toggle} onPreset={preset} />
        <div className="toggles">
          <label className="switch">
            <input type="checkbox" checked={fill} onChange={(e) => setFill(e.target.checked)} />
            Panels
          </label>
          <label className="switch">
            <input type="checkbox" checked={names} onChange={(e) => setNames(e.target.checked)} />
            Names
          </label>
        </div>
      </div>
      <div className="viewer-canvas" ref={vp.viewport}>
        <svg ref={vp.svg} width={vp.size.width} height={vp.size.height} {...vp.svgProps} role="img" aria-label="Dieline preview">
          <GeometryLayer scene={scene} transform={vp.view} hidden={hidden} fill={fill} names={names} />
          <Rulers
            transform={vp.view}
            width={vp.size.width}
            height={vp.size.height}
            origin={{ x: scene.bbox.x_min, y: scene.bbox.y_max }}
          />
        </svg>
        <ZoomBar zoom={vp.zoom} onFit={vp.reset} zoomPercent={vp.zoomPercent} />
        {empty && <div className="viewer-empty">Nothing to draw yet.</div>}
        <div className="viewer-size tabular">
          {(scene.bbox.x_max - scene.bbox.x_min).toFixed(1)} × {(scene.bbox.y_max - scene.bbox.y_min).toFixed(1)} mm
          {scene.pieces.length > 1 && ` · ${scene.pieces.length} pieces`}
        </div>
      </div>
    </div>
  );
}
