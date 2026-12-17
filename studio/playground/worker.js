// All source and imports stay in this worker. Only the fixed processor runs as Python.
importScripts("./pyodide.js");

async function initialize() {
  const [py, archive] = await Promise.all([
    loadPyodide({ indexURL: new URL(".", self.location.href).href }),
    fetch("./processor.zip").then(r => r.arrayBuffer()),
  ]);
  py.unpackArchive(archive, "zip");
  py.runPython(`
import json, odl_lang

def process(request):
    job = json.loads(request)
    main = job["main"]
    result = odl_lang.resolve(job["files"][main], job["params"], files=job["files"], path=main)
    if job["export"]:
        if not result["valid"]:
            raise ValueError("Resolve all errors before exporting.")
        return json.dumps({"text": odl_lang.to_dxf(result), "name": result["design"]["name"]})
    return json.dumps(result, allow_nan=False)
`);
  return py.globals.get("process");
}

const ready = initialize();
self.onmessage = async ({ data }) => {
  try {
    const process = await ready;
    self.postMessage({ id: data.id, result: JSON.parse(process(JSON.stringify(data))) });
  } catch (error) {
    self.postMessage({ id: data.id, error: String(error) });
  }
};
