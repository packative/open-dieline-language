const pct = new Intl.NumberFormat("en", { style: "percent" });

/** View navigation only: zoom out, the zoom level, zoom in, fit. */
export function ZoomBar({
  zoom,
  onFit,
  zoomPercent,
}: {
  zoom(factor: number): void;
  onFit(): void;
  zoomPercent: number;
}) {
  return (
    <div className="zoombar" role="toolbar" aria-label="Zoom">
      <button type="button" className="icon" aria-label="Zoom out" title="Zoom out" onClick={() => zoom(0.8)}>
        <svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true"><path d="M5 10h10" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" /></svg>
      </button>
      <output className="tabular" aria-label="Zoom level">{pct.format(zoomPercent / 100)}</output>
      <button type="button" className="icon" aria-label="Zoom in" title="Zoom in" onClick={() => zoom(1.25)}>
        <svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true"><path d="M5 10h10M10 5v10" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" /></svg>
      </button>
      <span className="divider" aria-hidden="true" />
      <button type="button" className="icon" aria-label="Fit" title="Fit to view" onClick={onFit}>
        <svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d="M3 7V3h4M13 3h4v4M17 13v4h-4M7 17H3v-4" /></svg>
      </button>
    </div>
  );
}
