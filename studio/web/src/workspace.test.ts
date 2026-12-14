import { describe, expect, it } from "vitest";
import { addFile, deleteFile, parseStored, renameFile, single, tabOrder, validPath } from "./workspace";

const ws = {
  files: {
    "carton.odl": 'odl 0.5\nimport "parts/closures.odl" as closures\n',
    "parts/closures.odl": 'odl 0.5\nimport "lids.odl" as lids\n',
    "parts/lids.odl": "odl 0.5\n",
  },
  main: "carton.odl",
  active: "carton.odl",
};

describe("workspace", () => {
  it("accepts only paths the server accepts", () => {
    expect(validPath("parts/a.odl")).toBe(true);
    for (const p of ["../a.odl", "/a.odl", "a/./b.odl", "a.txt", "a//b.odl"]) expect(validPath(p)).toBe(false);
  });
  it("adds a component file, opens it, refuses duplicates", () => {
    const next = addFile(ws, "parts/handles");
    expect(next.active).toBe("parts/handles.odl");
    expect(next.files["parts/handles.odl"]).toContain('import "parts/handles.odl" as parts');
    expect(() => addFile(next, "parts/handles.odl")).toThrow(/exists/);
    expect(() => addFile(ws, "../x")).toThrow(/not a file name/);
  });
  it("renames a file and rewrites the imports that name it, and its own imports", () => {
    const next = renameFile(ws, "parts/closures.odl", "lib/closures.odl");
    expect(next.files["carton.odl"]).toContain('import "lib/closures.odl" as closures');
    expect(next.files["lib/closures.odl"]).toContain('import "../parts/lids.odl" as lids');
    expect(next.files["parts/closures.odl"]).toBeUndefined();
    const main = renameFile(ws, "carton.odl", "box");
    expect(main.main).toBe("box.odl");
  });
  it("never deletes the main file", () => {
    expect(() => deleteFile(ws, "carton.odl")).toThrow();
    expect(deleteFile({ ...ws, active: "parts/lids.odl" }, "parts/lids.odl").active).toBe("carton.odl");
  });
  it("orders tabs main first", () => {
    expect(tabOrder({ ...ws, main: "parts/lids.odl" })[0]).toBe("parts/lids.odl");
  });
  it("reads back only a sound stored workspace", () => {
    expect(parseStored(JSON.stringify(ws))).toEqual(ws);
    expect(parseStored("{")).toBeNull();
    expect(parseStored(JSON.stringify({ files: {}, main: "x.odl" }))).toBeNull();
    expect(single("odl 0.5\n").main).toBe("main.odl");
  });
});
