"""Bundle the static Studio after the documentation and web builds."""
import json
import shutil
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import lark

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
from server import examples

out = ROOT / "site/playground"
runtime = Path(sys.argv[1])
shutil.copytree(ROOT / "studio/web/dist", out, dirs_exist_ok=True)
for name in ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"):
    shutil.copyfile(runtime / name, out / name)
shutil.copyfile(HERE / "worker.js", out / "worker.js")
(out / "examples.json").write_text(json.dumps(examples()), encoding="utf-8")
with ZipFile(out / "processor.zip", "w", compression=ZIP_DEFLATED) as archive:
    for package in (ROOT / "validator/odl_lang", Path(lark.__file__).parent):
        for path in sorted(package.rglob("*")):
            if path.is_file() and path.suffix in {".py", ".lark"}:
                archive.write(path, path.relative_to(package.parent))
    archive.write(ROOT / "LICENSE", "odl_lang/LICENSE")
    from importlib.metadata import distribution
    dist = distribution("lark")
    for entry in dist.files:
        if entry.name.startswith("LICENSE"):
            archive.write(dist.locate_file(entry), "lark/" + entry.name)
