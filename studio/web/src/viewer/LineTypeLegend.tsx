import { inLegendOrder, styleOf, type CustomStyles, type Layer, type LineStyle } from "./lineStyle";

/** A line type's sample stroke, dimmed while the type is hidden. */
export function LineSwatch({ style: s, visible }: { style: LineStyle; visible: boolean }) {
  return (
    <svg width="24" height="8" aria-hidden="true" style={{ opacity: visible ? 1 : 0.4 }}>
      <path d="M0 4H24" stroke={s.stroke} strokeWidth={s.width} strokeDasharray={s.dash.join(" ")} />
    </svg>
  );
}

export type Preset = "all" | "folds" | "cut";

/**
 * Toggles for every line kind the dieline uses, plus quick filters: everything, the cut
 * with every folding line, or the cut alone.
 */
export function LineTypeLegend({
  present,
  custom,
  hidden,
  onToggle,
  onPreset,
}: {
  present: Layer[];
  custom: CustomStyles;
  hidden: Set<Layer>;
  onToggle(layer: Layer): void;
  onPreset(preset: Preset): void;
}) {
  return (
    <div className="legend" role="group" aria-label="Line types">
      <div className="segmented" role="group" aria-label="Quick filter">
        <button type="button" onClick={() => onPreset("all")}>All</button>
        <button type="button" onClick={() => onPreset("folds")}>Cut + folds</button>
        <button type="button" onClick={() => onPreset("cut")}>Cut only</button>
      </div>
      {inLegendOrder(present).map((layer) => {
        const style = styleOf(layer, custom);
        const visible = !hidden.has(layer);
        return (
          <button
            key={layer}
            type="button"
            className={`chip${visible ? "" : " off"}`}
            aria-pressed={visible}
            title={`${visible ? "Hide" : "Show"} ${style.label.toLowerCase()}`}
            onClick={() => onToggle(layer)}
          >
            <LineSwatch style={style} visible={visible} />
            {style.label}
          </button>
        );
      })}
    </div>
  );
}
