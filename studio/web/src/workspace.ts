// The files open in the studio: a main file, which holds the design the preview draws,
// and the files it imports (2.1). Pure functions, so the rules are testable.

import { importTarget, relativePath } from "./odl/language";

export type Workspace = {
  files: Record<string, string>;
  /** The file that is resolved and drawn. */
  main: string;
  /** The file in the editor. */
  active: string;
};

export const MAX_FILES = 64;

/** A path the server accepts: relative, with "/", ending in .odl, no `.` or `..` parts. */
export function validPath(path: string): boolean {
  return (
    path.endsWith(".odl") &&
    !path.startsWith("/") &&
    !path.includes("\\") &&
    path.split("/").every((p) => p !== "" && p !== "." && p !== "..") &&
    /^[\w./ -]+$/.test(path)
  );
}

/** `name` made into a workspace path: `.odl` added, spaces trimmed. */
export function normalizePath(name: string): string {
  const p = name.trim().replace(/^\.\/+/, "").replace(/\/+/g, "/");
  return p.endsWith(".odl") ? p : `${p}.odl`;
}

export function single(text: string, path = "main.odl"): Workspace {
  return { files: { [path]: text }, main: path, active: path };
}

const COMPONENT_TEMPLATE = (name: string) => `odl 0.6

# Components for other files: import this file with
#   import "${name}" as parts
# and place a component with  use NAME: parts.flap(depth: 30mm) on EDGE

component flap(depth: length = 30mm) on edge {
  panel flap: flap = extend(depth, taper: 10deg) on edge
  export flap
}
`;

/** Add a file; the text defaults to a component file. Throws with a message a person can read. */
export function addFile(ws: Workspace, name: string, text?: string): Workspace {
  const path = normalizePath(name);
  if (!validPath(path)) throw new Error(`"${name}" is not a file name: use letters, digits, "-", "_" and "/"`);
  if (ws.files[path] !== undefined) throw new Error(`${path} exists already`);
  if (Object.keys(ws.files).length >= MAX_FILES) throw new Error(`A workspace holds at most ${MAX_FILES} files`);
  return {
    ...ws,
    files: { ...ws.files, [path]: text ?? COMPONENT_TEMPLATE(relativePath(ws.main, path)) },
    active: path,
  };
}

/** Rename a file and rewrite the imports that name it, in every file. */
export function renameFile(ws: Workspace, from: string, name: string): Workspace {
  const to = normalizePath(name);
  if (to === from) return ws;
  if (!validPath(to)) throw new Error(`"${name}" is not a file name: use letters, digits, "-", "_" and "/"`);
  if (ws.files[to] !== undefined) throw new Error(`${to} exists already`);
  const files: Record<string, string> = {};
  for (const [p, text] of Object.entries(ws.files)) {
    const path = p === from ? to : p;
    files[path] = text.replace(/(\bimport\s+")([^"]*)(")/g, (m, a, spec, b) => {
      const target = importTarget(p, spec);
      if (target === from) return a + relativePath(path, to) + b;
      if (p === from && target !== null && ws.files[target] !== undefined) return a + relativePath(path, target) + b;
      return m;
    });
  }
  return {
    files,
    main: ws.main === from ? to : ws.main,
    active: ws.active === from ? to : ws.active,
  };
}

export function deleteFile(ws: Workspace, path: string): Workspace {
  if (path === ws.main) throw new Error("The main file cannot be deleted");
  const files = { ...ws.files };
  delete files[path];
  return { ...ws, files, active: ws.active === path ? ws.main : ws.active };
}

/** The files in tab order: the main file first, then by path. */
export function tabOrder(ws: Workspace): string[] {
  return [ws.main, ...Object.keys(ws.files).filter((p) => p !== ws.main).sort()];
}

/** A workspace read back from storage, or null when it is not one. */
export function parseStored(raw: string | null): Workspace | null {
  if (!raw) return null;
  try {
    const v = JSON.parse(raw);
    if (!v || typeof v !== "object" || typeof v.main !== "string" || typeof v.files !== "object") return null;
    const files: Record<string, string> = {};
    for (const [p, t] of Object.entries(v.files)) if (typeof t === "string" && validPath(p)) files[p] = t;
    if (files[v.main] === undefined) return null;
    return { files, main: v.main, active: typeof v.active === "string" && files[v.active] !== undefined ? v.active : v.main };
  } catch {
    return null;
  }
}
