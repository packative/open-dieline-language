"""The studio server: examples, resolve and DXF export, for one file and for workspaces."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import server  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SLEEVE = (ROOT / "examples" / "00-sleeve.odl").read_text(encoding="utf-8")


@pytest.fixture
def client():
    return TestClient(server.app)


def test_examples_and_resolve(client):
    files = [e["file"] for e in client.get("/api/examples").json()]
    assert "00-sleeve.odl" in files
    r = client.post("/api/resolve", json={"source": SLEEVE, "params": {"L": "120mm"}}).json()
    assert r["valid"] and r["pieces"]


def test_resolve_reports_errors_as_diagnostics(client):
    r = client.post("/api/resolve", json={"source": "odl 0.5\ndesign d {\n  panel a = rect(L, 1mm)\n}\n"}).json()
    assert not r["valid"] and r["diagnostics"][0]["code"] == "E200"


def test_dxf_download_and_refusal(client):
    ok = client.post("/api/dxf", json={"source": SLEEVE})
    assert ok.status_code == 200 and ok.text.rstrip().endswith("EOF")
    bad = client.post("/api/dxf", json={"source": SLEEVE, "params": {"L": "1mm"}})
    assert bad.status_code == 422


# --- workspaces of several files ------------------------------------------------------

CARTON = (ROOT / "examples" / "02-tuck-end-carton.odl").read_text(encoding="utf-8")
CLOSURE = CARTON[CARTON.index("component tuck_closure"):CARTON.index("design tuck_end")]
WORKSPACE = {
    "carton.odl": CARTON.replace(CLOSURE, "")
    .replace("odl 0.5\n", 'odl 0.5\nimport "parts/closures.odl" as closures\n', 1)
    .replace("tuck_closure(", "closures.tuck_closure("),
    "parts/closures.odl": "odl 0.5\n" + CLOSURE,
}


def test_resolve_a_workspace(client):
    r = client.post("/api/resolve", json={"files": WORKSPACE, "main": "carton.odl"}).json()
    assert r["valid"], r["diagnostics"]
    broken = {**WORKSPACE, "parts/closures.odl": WORKSPACE["parts/closures.odl"].replace("extend(depth)", "extend(dx)")}
    r = client.post("/api/resolve", json={"files": broken, "main": "carton.odl"}).json()
    assert r["diagnostics"][0]["file"] == "parts/closures.odl"
    assert client.post("/api/dxf", json={"files": WORKSPACE, "main": "carton.odl"}).status_code == 200


@pytest.mark.parametrize("path", ["../x.odl", "/abs.odl", "a/../b.odl", "notes.txt", "a//b.odl"])
def test_a_workspace_path_must_stay_inside(client, path):
    r = client.post("/api/resolve", json={"files": {**WORKSPACE, path: "odl 0.5\n"}, "main": "carton.odl"})
    assert r.status_code == 422


def test_the_main_file_must_be_in_the_workspace(client):
    assert client.post("/api/resolve", json={"files": WORKSPACE, "main": "x.odl"}).status_code == 422


def test_the_workspace_examples_resolve(client):
    workspaces = [e for e in client.get("/api/examples").json() if "files" in e]
    assert workspaces
    for ex in workspaces:
        r = client.post("/api/resolve", json={"files": ex["files"], "main": ex["main"]}).json()
        assert r["valid"], (ex["file"], r["diagnostics"])
