// The preview must draw what an export writes: for every example, the TypeScript dedupe
// yields the same line count per kind as the Python processor's `tooling_of_piece`.
import { execFileSync } from "node:child_process";
import { describe, expect, it } from "vitest";
import { toolingOfPiece } from "./tooling";
import type { Resolved } from "./types";
import { buildScene } from "../viewer/scene";

const script = `
import glob, json, odl_lang
from odl_lang.tooling import tooling_of_piece
out = {}
for f in sorted(glob.glob("../../examples/*.odl")):
    r = odl_lang.resolve(open(f, encoding="utf-8").read())
    counts = []
    for p in r["pieces"]:
        c = {}
        for k, _ in tooling_of_piece(p):
            c[k] = c.get(k, 0) + 1
        counts.append(c)
    out[f] = {"resolved": r, "counts": counts}
print(json.dumps(out))
`;

const data: Record<string, { resolved: Resolved; counts: Record<string, number>[] }> = JSON.parse(
  execFileSync("python3", ["-c", script], { cwd: __dirname + "/../..", maxBuffer: 64 << 20 }).toString(),
);

describe("tooling parity with the processor", () => {
  for (const [file, { resolved, counts }] of Object.entries(data)) {
    it(file, () => {
      expect(resolved.valid).toBe(true);
      resolved.pieces.forEach((piece, i) => {
        const c: Record<string, number> = {};
        for (const item of toolingOfPiece(piece)) c[item.kind] = (c[item.kind] ?? 0) + 1;
        expect(c).toEqual(counts[i]);
      });
      const scene = buildScene(resolved);
      expect(scene.primitives.length).toBeGreaterThan(0);
      expect(scene.bbox.x_max).toBeGreaterThan(scene.bbox.x_min);
    });
  }
});
