/** A drag handle; reports the pointer position as a fraction of the parent's size. */
export function Splitter({ direction, onDrag }: { direction: "row" | "column"; onDrag(fraction: number): void }) {
  return (
    <div
      className={`splitter ${direction}`}
      role="separator"
      aria-orientation={direction === "column" ? "vertical" : "horizontal"}
      onPointerDown={(e) => {
        const parent = e.currentTarget.parentElement!;
        e.currentTarget.setPointerCapture(e.pointerId);
        const move = (ev: PointerEvent) => {
          const r = parent.getBoundingClientRect();
          onDrag(direction === "column" ? (ev.clientX - r.left) / r.width : (ev.clientY - r.top) / r.height);
        };
        const up = () => {
          window.removeEventListener("pointermove", move);
          window.removeEventListener("pointerup", up);
        };
        window.addEventListener("pointermove", move);
        window.addEventListener("pointerup", up);
      }}
    />
  );
}
