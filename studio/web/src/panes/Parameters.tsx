import { textOf, type Diagnostic, type Parameter } from "../odl/types";
import type { Params } from "../api";

const UNIT: Record<string, string> = { length: "mm", angle: "deg" };

function shown(p: Parameter, override: string | undefined): string {
  if (override !== undefined) return override.replace(/(mm|deg)$/, "");
  const v = p.value;
  return typeof v === "number" ? String(Math.round(v * 1000) / 1000) : String(v ?? "");
}

/** Inputs for the design's parameters; a value is sent as an override of the default. */
/** The message of a diagnostic about the parameter `name` (E201, E203 name it first). */
export function parameterProblem(name: string, diagnostics: Diagnostic[]): string | undefined {
  const d = diagnostics.find(
    (x) => x.severity === "error" && (x.message.startsWith(`\`${name}\``) || x.message.includes(` of \`${name}\``)),
  );
  return d?.message;
}

export function Parameters({
  parameters,
  values,
  onChange,
  diagnostics = [],
}: {
  parameters: Record<string, Parameter>;
  values: Params;
  onChange(values: Params): void;
  diagnostics?: Diagnostic[];
}) {
  const names = Object.keys(parameters);
  const overridden = Object.keys(values).length;
  if (!names.length)
    return (
      <div className="muted pad">
        This design has no parameters.
        {overridden > 0 && (
          <button type="button" className="link" onClick={() => onChange({})}>
            Reset all
          </button>
        )}
      </div>
    );
  const set = (name: string, value: string | null) => {
    const next = { ...values };
    if (value === null) delete next[name];
    else next[name] = value;
    onChange(next);
  };
  return (
    <div className="params">
      {overridden > 0 && (
        <div className="params-bar">
          <span className="muted">
            {overridden} changed {overridden === 1 ? "value" : "values"}
          </span>
          <button type="button" className="link" onClick={() => onChange({})}>
            Reset all
          </button>
        </div>
      )}
      {names.map((name) => {
        const p = parameters[name];
        const label = textOf(p.label);
        const unit = UNIT[p.type];
        const changed = values[name] !== undefined;
        const problem = changed ? parameterProblem(name, diagnostics) : undefined;
        let input;
        if (p.type === "bool")
          input = (
            <input
              type="checkbox"
              checked={String(values[name] ?? p.value) === "true"}
              onChange={(e) => set(name, String(e.target.checked))}
            />
          );
        else if (p.type === "enum" && p.values)
          input = (
            <select value={values[name] ?? String(p.value)} onChange={(e) => set(name, e.target.value)}>
              {p.values.map((v) => (
                <option key={v.name} value={v.name}>
                  {textOf(v.label) || v.name}
                </option>
              ))}
            </select>
          );
        else if (["length", "angle", "number", "int"].includes(p.type))
          input = (
            <span className="number">
              <input
                type="number"
                className="tabular"
                step={p.type === "int" ? 1 : "any"}
                aria-invalid={problem ? true : undefined}
                min={p.range?.[0]}
                max={p.range?.[1]}
                value={shown(p, values[name])}
                onChange={(e) => set(name, e.target.value === "" ? null : `${e.target.value}${unit ?? ""}`)}
              />
              {unit && <span className="unit">{unit}</span>}
            </span>
          );
        else input = <span className="muted tabular">{String(p.value)}</span>;
        return (
          <label key={name} className={`param${changed ? " changed" : ""}${problem ? " invalid" : ""}`} title={label}>
            <span className="name">
              <code>{name}</code>
              {label && <span className="label">{label}</span>}
              {p.drawn !== undefined && p.drawn !== p.value && (
                <span className="drawn tabular">
                  Drawn at {typeof p.drawn === "number" ? Math.round(p.drawn * 1000) / 1000 : String(p.drawn)}
                  {unit ? ` ${unit}` : ""}
                </span>
              )}
              {problem && (
                <span className="problem">
                  {p.range && /outside its range/.test(problem)
                    ? `Allowed ${p.range.map((v) => (v === null ? "*" : String(v))).join("–")}${unit ? ` ${unit}` : ""}`
                    : problem.replace(/^`[^`]+`\s*/, "")}
                </span>
              )}
            </span>
            {input}
            {changed && (
              <button type="button" className="link" onClick={() => set(name, null)} title="Back to the default">
                Reset
              </button>
            )}
          </label>
        );
      })}
    </div>
  );
}
