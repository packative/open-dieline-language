import Decimal from "decimal.js-light";
import { textOf, type Dimension } from "../odl/types";

/** Format from resolved coordinates, before the scene offsets pieces for display. */
export function dimensionLabel(d: Dimension, legacyValue: number, styled: boolean): string {
  const label = textOf(d.label);
  if (!styled) return `${label ? label + " " : ""}${Math.round(legacyValue * 100) / 100}`;
  if (d.label !== undefined) return label;

  // Binary floating point can put an exact half just below the rounding boundary.
  const x = new Decimal(d.to[0]).minus(d.from[0]);
  const y = new Decimal(d.to[1]).minus(d.from[1]);
  const length = d.along === "x" ? x.abs() : d.along === "y" ? y.abs() : x.times(x).plus(y.times(y)).sqrt();
  let value = length;
  if (d.unit === "in" || d.unit === "pt") value = length.times(d.unit === "pt" ? 72 : 1).div("25.4");
  if (d.unit === "cm" || d.unit === "m") value = length.div(d.unit === "cm" ? 10 : 1000);
  const number = d.decimals === undefined
    ? value.toDecimalPlaces(2, Decimal.ROUND_HALF_UP).toString()
    : value.toFixed(d.decimals, Decimal.ROUND_HALF_UP);
  return d.unit ? `${number} ${d.unit}` : number;
}
