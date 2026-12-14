// The editor's vocabulary follows the processor, and the file scan finds what completion needs.
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { EditorState } from "@codemirror/state";
import { CompletionContext, type CompletionResult } from "@codemirror/autocomplete";
import { describe, expect, it } from "vitest";
import { KINDS, RESERVED, importTarget, relativePath, scan, visibleComponents } from "./language";
import { odlCompletions, odlParser, openCall, definitionFile } from "./codemirror";

const python = (code: string) =>
  JSON.parse(execFileSync("python3", ["-c", code], { cwd: __dirname + "/../.." }).toString());

const root = __dirname + "/../../../..";
const carton = readFileSync(root + "/studio/examples/tuck-end-with-parts/carton.odl", "utf-8");
const closures = readFileSync(root + "/studio/examples/tuck-end-with-parts/parts/closures.odl", "utf-8");
const files = { "carton.odl": carton, "parts/closures.odl": closures };

describe("vocabulary", () => {
  it("reserved words are the processor's", () => {
    const words = python("import json, odl_lang; print(json.dumps(sorted(odl_lang.reserved_words())))");
    expect([...RESERVED].sort()).toEqual(words);
  });
  it("line kinds are the processor's", () => {
    const kinds = python(
      "import json; from odl_lang.evaluate import KNOWN_KINDS; print(json.dumps(sorted(KNOWN_KINDS)))",
    );
    expect(KINDS.map((k) => k.label).sort()).toEqual(kinds);
  });
});

describe("scan", () => {
  it("finds imports, components with their parameters, params and declared names", () => {
    const s = scan(carton);
    expect(s.imports).toEqual([{ path: "parts/closures.odl", alias: "closures", line: 5 }]);
    expect(s.params.map((p) => p.name)).toContain("L");
    expect(s.params.find((p) => p.name === "L")?.label).toBe("Inner length");
    expect(s.names.some((n) => n.name === "top" && n.kind === "instance")).toBe(true);
    const c = scan(closures).components[0];
    expect(c.name).toBe("tuck_closure");
    expect(c.on).toBe("edge");
    expect(c.params).toEqual([
      { name: "depth", type: "length", default: undefined },
      { name: "tuck_depth", type: "length", default: "15mm" },
      { name: "corner", type: "length", default: "3mm" },
    ]);
  });
  it("ignores names in comments", () => {
    expect(scan("# panel ghost = rect(1mm, 1mm)\n").names).toEqual([]);
  });
  it("sees the components of imported files under their alias", () => {
    expect(visibleComponents("carton.odl", files).map((c) => c.qualified)).toEqual(["closures.tuck_closure"]);
  });
  it("resolves import paths like the processor", () => {
    expect(importTarget("parts/a.odl", "b.odl")).toBe("parts/b.odl");
    expect(importTarget("parts/a.odl", "../main.odl")).toBe("main.odl");
    expect(importTarget("main.odl", "../x.odl")).toBeNull();
    expect(relativePath("parts/a.odl", "lib/b.odl")).toBe("../lib/b.odl");
    expect(relativePath("main.odl", "parts/b.odl")).toBe("parts/b.odl");
  });
});

function complete(doc: string, path = "carton.odl", all: Record<string, string> = files): string[] {
  const state = EditorState.create({ doc });
  const ctx = new CompletionContext(state, doc.length, true);
  const result = odlCompletions(() => ({ path, files: { ...all, [path]: doc } }))(ctx) as CompletionResult | null;
  return (result?.options ?? []).map((o) => o.label);
}

describe("completion", () => {
  const head = carton.slice(0, carton.indexOf("design tuck_end"));
  it("offers the components of an import after its alias", () => {
    expect(complete(head + "design d {\n  use x: closures.")).toEqual(["tuck_closure"]);
  });
  it("offers components after `use NAME:`", () => {
    expect(complete(head + "design d {\n  use x: ")).toContain("closures.tuck_closure");
  });
  it("offers a component's parameters inside its call", () => {
    expect(complete(head + "design d {\n  use x: closures.tuck_closure(")).toEqual(
      expect.arrayContaining(["depth: ", "tuck_depth: ", "corner: "]),
    );
  });
  it("offers line kinds after `as`, types after `param NAME:`, roles after `panel NAME:`", () => {
    expect(complete("odl 0.5\ndesign d {\n  hinge h: a ~ b as ")).toContain("perf_crease");
    expect(complete("odl 0.5\ndesign d {\n  param L: ")).toContain("length");
    expect(complete("odl 0.5\ndesign d {\n  panel p: ")).toContain("wall");
  });
  it("offers the other files inside `import \"`", () => {
    expect(complete('odl 0.5\nimport "', "parts/x.odl", { ...files, "parts/x.odl": "" })).toEqual(
      expect.arrayContaining(["../carton.odl", "closures.odl"]),
    );
  });
  it("offers declared names and functions while typing", () => {
    const labels = complete("odl 0.5\ndesign d {\n  param Length: length = 1mm\n  let a = Le");
    expect(labels).toContain("Length");
    expect(labels).toContain("max");
  });
  it("offers nothing in a comment", () => {
    expect(complete("odl 0.5\n# use x: ")).toEqual([]);
  });
});

describe("editor helpers", () => {
  it("finds the open call", () => {
    expect(openCall("use x: closures.tuck(depth: max(1mm, ")).toBe("max");
    expect(openCall("use x: closures.tuck(depth: max(1mm, 2mm), ")).toBe("closures.tuck");
    expect(openCall("let a = 1")).toBeNull();
  });
  it("goes to the file of an import or an imported component", () => {
    const state = EditorState.create({ doc: carton });
    const ws = { path: "carton.odl", files };
    expect(definitionFile(state, carton.indexOf("import \"parts") + 10, ws)).toBe("parts/closures.odl");
    expect(definitionFile(state, carton.indexOf("closures.tuck_closure(") + 12, ws)).toBe("parts/closures.odl");
    expect(definitionFile(state, carton.indexOf("design") + 2, ws)).toBeNull();
  });
});

describe("highlighting", () => {
  function tokens(line: string): [string, string | null][] {
    const out: [string, string | null][] = [];
    const state = odlParser.startState!(2);
    // a minimal StringStream
    const { StringStream } = require("@codemirror/language") as typeof import("@codemirror/language");
    const stream = new StringStream(line, 2, 2);
    while (!stream.eol()) {
      const style = odlParser.token(stream, state);
      out.push([line.slice(stream.start, stream.pos), style]);
      stream.start = stream.pos;
    }
    return out.filter(([text]) => text.trim());
  }
  it("tells keywords, definitions, numbers, kinds, functions, strings and comments apart", () => {
    const t = Object.fromEntries(tokens('panel lid: closure = extend(30mm) on top.right as crease "x" # c'));
    expect(t["panel"]).toBe("keyword");
    expect(t["lid"]).toBe("variableName.definition");
    expect(t["closure"]).toBe("atom");
    expect(t["extend"]).toBe("variableName.function.standard");
    expect(t["30mm"]).toBe("number");
    expect(t["crease"]).toBe("atom");
    expect(t['"x"']).toBe("string");
    expect(t["# c"]).toBe("comment");
  });
});

describe("hover", () => {
  it("escapes source text before it becomes markup", async () => {
    const { escapeHtml } = await import("./codemirror");
    expect(escapeHtml('<svg onload="x()">&')).toBe("&lt;svg onload=&quot;x()&quot;&gt;&amp;");
  });
});
