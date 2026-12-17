import type { Params, Program } from "./api";

let worker: Worker | undefined;
let serial = 0;

// Share the runtime across edits. Ignore stale replies and replace a stalled worker.
export function processLocal<T>(program: Program, params: Params, dxf: boolean, signal?: AbortSignal): Promise<T> {
  const id = ++serial;
  const active = worker ??= new Worker(new URL("worker.js", document.baseURI));
  return new Promise((resolve, reject) => {
    function cleanup() {
      clearTimeout(timer);
      active.removeEventListener("message", receive);
      active.removeEventListener("error", fail);
      signal?.removeEventListener("abort", abort);
    }
    function fail() {
      cleanup();
      active.terminate();
      if (worker === active) worker = undefined;
      reject(new Error("The local processor stopped. Edit the program to retry."));
    }
    function abort() {
      cleanup();
      reject(new DOMException("Cancelled", "AbortError"));
    }
    function receive({ data }: MessageEvent) {
      if (data.id !== id) return;
      cleanup();
      if (data.error) reject(new Error(data.error));
      else resolve(data.result);
    }
    const timer = setTimeout(fail, 60000);
    active.addEventListener("error", fail);
    active.addEventListener("message", receive);
    signal?.addEventListener("abort", abort);
    if (signal?.aborted) return abort();
    active.postMessage({ ...program, params, id, export: dxf });
  });
}
