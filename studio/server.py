"""ODL Studio server: resolves ODL for the preview and exports DXF.

    uvicorn server:app --port 8010         (from this directory)

The built web app in ``web/dist`` is served at ``/``.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional, Union

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import odl_lang

ROOT = Path(__file__).resolve().parents[1]
DIST = Path(__file__).resolve().parent / "web" / "dist"

app = FastAPI(title="ODL Studio", docs_url=None, redoc_url=None)


MAX_FILES = 64
MAX_FILE_BYTES = 1_000_000


class Program(BaseModel):
    """A program: one file (`source`), or a workspace of files (`files`) and its `main` file."""
    # typing forms, not `X | None`: pydantic evaluates these at run time (Python 3.9)
    source: Optional[str] = None
    files: Dict[str, str] = {}
    main: str = "main.odl"
    params: Dict[str, Union[str, float, bool]] = {}
    design: Optional[str] = None

    def workspace(self) -> tuple[str, dict[str, str], str]:
        """(main source, every file, main path); 422 on paths or sizes a workspace may not have."""
        files = dict(self.files)
        if self.source is not None:
            files[self.main] = self.source
        if len(files) > MAX_FILES:
            raise HTTPException(422, f"at most {MAX_FILES} files")
        for path, text in files.items():
            if not workspace_path(path):
                raise HTTPException(422, f"not a workspace path: {path!r}")
            if len(text.encode("utf-8")) > MAX_FILE_BYTES:
                raise HTTPException(422, f"{path} is larger than {MAX_FILE_BYTES} bytes")
        if self.main not in files:
            raise HTTPException(422, f"the main file {self.main!r} is not in the workspace")
        return files[self.main], files, self.main


def workspace_path(path: str) -> bool:
    """A relative path inside the workspace, with "/", ending in .odl."""
    parts = path.split("/")
    return (path.endswith(".odl") and not path.startswith("/") and "\\" not in path
            and all(p and p not in (".", "..") for p in parts))


def run(req: Program) -> dict:
    source, files, main = req.workspace()
    return odl_lang.resolve(source, req.params, design=req.design, files=files, path=main)


class DxfRequest(Program):
    annotations: bool = True
    force: bool = False


STUDIO_EXAMPLES = Path(__file__).resolve().parent / "examples"


@app.get("/api/examples")
def examples() -> list[dict]:
    """The language's examples (one file each), then the studio's examples of several files.

    A workspace example has `files` and `main`; `source` is its main file.
    """
    out: list[dict] = [{"file": p.name, "source": p.read_text(encoding="utf-8")}
                       for p in sorted((ROOT / "examples").glob("*.odl"))]
    for folder in sorted(p for p in STUDIO_EXAMPLES.iterdir() if p.is_dir()):
        files = {f.relative_to(folder).as_posix(): f.read_text(encoding="utf-8")
                 for f in sorted(folder.rglob("*.odl"))}
        main = next(p for p in files if "/" not in p)
        out.append({"file": folder.name, "source": files[main], "files": files, "main": main})
    return out


@app.post("/api/resolve")
def resolve(req: Program) -> dict:
    try:
        return run(req)
    except HTTPException:
        raise
    except Exception as exc:  # report a processor defect as a diagnostic, not a 500
        return {"valid": False, "pieces": [], "diagnostics": [
            {"code": "E000", "severity": "error", "message": f"processor error: {exc}"}]}


@app.post("/api/dxf")
def dxf(req: DxfRequest) -> Response:
    result = run(req)
    if not result["valid"] and not req.force:
        errors = [f"{d['code']} {d['message']}" for d in result["diagnostics"] if d["severity"] == "error"]
        raise HTTPException(422, "; ".join(errors) or "a check failed")
    name = (result.get("design") or {}).get("name") or "dieline"
    text = odl_lang.to_dxf(result, annotations=req.annotations)
    return Response(text, media_type="application/dxf",
                    headers={"Content-Disposition": f'attachment; filename="{name}.dxf"'})


@app.get("/api/info")
def info() -> dict:
    return {"odl": odl_lang.VERSION}


if DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    def spa(path: str) -> FileResponse:
        file = DIST / path
        if path and file.is_file() and DIST in file.resolve().parents:
            return FileResponse(file)
        return FileResponse(DIST / "index.html")
