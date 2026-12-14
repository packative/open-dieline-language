import type { Resolved } from "./odl/types";

export type Params = Record<string, string>;

export type Example = { file: string; source: string; files?: Record<string, string>; main?: string };

export async function getExamples(): Promise<Example[]> {
  const r = await fetch("/api/examples");
  if (!r.ok) throw new Error(`examples: ${r.status}`);
  return r.json();
}

/** The files of the editor and the main file, which holds the design the preview draws. */
export type Program = { files: Record<string, string>; main: string };

export async function resolve(program: Program, params: Params, signal?: AbortSignal): Promise<Resolved> {
  const r = await fetch("/api/resolve", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...program, params }),
    signal,
  });
  if (!r.ok) {
    const detail = await r.json().catch(() => ({ detail: r.statusText }));
    throw new Error(typeof detail.detail === "string" ? detail.detail : `resolve: ${r.status}`);
  }
  return r.json();
}

export async function downloadDxf(program: Program, params: Params): Promise<void> {
  const r = await fetch("/api/dxf", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...program, params }),
  });
  if (!r.ok) {
    const detail = await r.json().catch(() => ({ detail: r.statusText }));
    throw new Error(detail.detail ?? "DXF export failed");
  }
  const name = /filename="([^"]+)"/.exec(r.headers.get("Content-Disposition") ?? "")?.[1] ?? "dieline.dxf";
  const url = URL.createObjectURL(await r.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}
