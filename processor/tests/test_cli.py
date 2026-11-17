"""The command line."""
import json
import subprocess
import sys

from conftest import ROOT

PROC = ROOT / "processor"
SLEEVE = str(ROOT / "examples" / "00-sleeve.odl")


def run(*args):
    return subprocess.run([sys.executable, "-m", "odl", *args], cwd=PROC, capture_output=True, text=True)


def test_check_valid_and_invalid():
    ok = run("check", SLEEVE)
    assert ok.returncode == 0 and "valid" in ok.stdout
    bad = run("check", SLEEVE, "--set", "L=500mm")
    assert bad.returncode == 1
    assert f"{SLEEVE}:6:3: E201 parameter `L` = 500mm is outside its range 30mm..300mm" in bad.stdout


def test_resolve_writes_files(tmp_path):
    out = run("resolve", SLEEVE, "--set", "L=120mm", "--json", str(tmp_path / "s.json"), "--svg",
              str(tmp_path / "s.svg"), "--solved", str(tmp_path / "s.odl"))
    assert out.returncode == 0, out.stderr
    data = json.loads((tmp_path / "s.json").read_text(encoding="utf-8"))
    assert data["valid"] and data["design"]["parameters"]["L"]["value"] == 120
    assert (tmp_path / "s.svg").read_text(encoding="utf-8").startswith("<svg")
    again = run("check", str(tmp_path / "s.odl"))
    assert again.returncode == 0, again.stdout
    to_stdout = run("resolve", SLEEVE)
    assert json.loads(to_stdout.stdout)["design"]["name"] == "sleeve"


def test_check_reports_both_sides_of_a_failed_check(tmp_path):
    src = tmp_path / "bad.odl"
    src.write_text("odl 0.3\ndesign d {\n  panel p = rect(10mm, 5mm)\n  check p.width == p.height \"square\"\n}\n",
                   encoding="utf-8")
    res = run("check", str(src))
    assert res.returncode == 1
    assert f"{src}:4:3: E250 check failed: square" in res.stdout
    assert "left side: 10mm" in res.stdout and "right side: 5mm" in res.stdout
