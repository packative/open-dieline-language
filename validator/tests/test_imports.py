"""Imports (2.1): components of other files, read through `files`."""
import json
import re
import subprocess
import sys
from pathlib import Path

from odl_lang import VERSION, directory_files, resolve

ROOT = Path(__file__).resolve().parents[2]
CARTON = (ROOT / "examples" / "02-tuck-end-carton.odl").read_text(encoding="utf-8")
CLOSURE = re.search(r"component tuck_closure.*?\n}\n", CARTON, re.S).group(0)
MAIN = (CARTON.replace(CLOSURE, "")
        .replace(f"odl {VERSION}\n", f'odl {VERSION}\nimport "parts/closures.odl" as closures\n', 1)
        .replace("tuck_closure(", "closures.tuck_closure("))
FILES = {"parts/closures.odl": "odl 0.5\n" + CLOSURE}


def errors(result):
    return [d for d in result["diagnostics"] if d["severity"] == "error"]


def test_an_imported_component_draws_what_the_same_component_in_the_file_draws():
    alone, split = resolve(CARTON), resolve(MAIN, files=FILES)
    assert split["valid"], split["diagnostics"]
    assert json.dumps(split["pieces"], sort_keys=True) == json.dumps(alone["pieces"], sort_keys=True)


def test_files_may_be_a_function():
    assert resolve(MAIN, files=FILES.get)["valid"]


def test_an_import_that_cannot_be_read_is_e102():
    (err,) = errors(resolve(MAIN))
    assert err["code"] == "E102" and err["line"] == 2 and "file" not in err


def test_an_import_outside_the_working_directory_is_e102():
    (err,) = errors(resolve(MAIN.replace('"parts/closures.odl"', '"../closures.odl"'), files=FILES))
    assert err["code"] == "E102" and "outside" in err["message"]


def test_a_cycle_of_imports_is_e102():
    files = {"parts/closures.odl": 'odl 0.5\nimport "../main.odl" as m\n' + CLOSURE, "main.odl": MAIN}
    (err,) = errors(resolve(MAIN, files=files))
    assert err["code"] == "E102" and "cycle" in err["message"] and err["file"] == "parts/closures.odl"


def test_an_error_in_an_imported_file_names_the_file():
    files = {"parts/closures.odl": "odl 0.5\n" + CLOSURE.replace("extend(depth)", "extend(depthx)")}
    (err,) = errors(resolve(MAIN, files=files))
    assert (err["code"], err["file"], err["line"]) == ("E200", "parts/closures.odl", 4)


def test_a_syntax_error_in_an_imported_file_names_the_file():
    (err,) = errors(resolve(MAIN, files={"parts/closures.odl": "odl 0.5\ncomponent x( {"}))
    assert (err["code"], err["file"], err["line"]) == ("E100", "parts/closures.odl", 2)


def test_an_imported_file_resolves_its_own_imports_relative_to_itself():
    files = {
        "parts/closures.odl": 'odl 0.5\nimport "lids.odl" as lids\n'
                              "component tuck_closure(depth: length, tuck_depth: length = 15mm,"
                              " corner: length = 3mm) on edge {\n"
                              "  use t: lids.tc(depth: depth, tuck_depth: tuck_depth, corner: corner) on edge\n"
                              "}\n",
        "parts/lids.odl": "odl 0.5\n" + CLOSURE.replace("tuck_closure", "tc"),
    }
    result = resolve(MAIN, files=files)
    panels = {p["name"] for p in result["pieces"][0]["panels"]}
    assert {"top.t.lid", "top.t.tuck"} <= panels
    # the main file cannot name a component of a file it does not import
    assert not resolve(MAIN.replace("closures.tuck_closure(", "lids.tc("), files=files)["valid"]


def test_a_design_of_an_imported_file_is_reported_as_not_supported_yet():
    (err,) = errors(resolve(MAIN, files={"parts/closures.odl": "odl 0.5\ndesign tuck_closure { }"}))
    assert err["code"] == "E240"


def test_directory_files_reads_inside_its_root_only(tmp_path):
    (tmp_path / "parts").mkdir()
    (tmp_path / "parts" / "closures.odl").write_text(FILES["parts/closures.odl"], encoding="utf-8")
    (tmp_path.parent / "secret.odl").write_text("odl 0.5\n", encoding="utf-8")
    read = directory_files(tmp_path)
    assert read("parts/closures.odl") == FILES["parts/closures.odl"]
    assert read("../secret.odl") is None and read("missing.odl") is None


def test_the_command_line_reads_imports_from_the_file_directory(tmp_path):
    (tmp_path / "parts").mkdir()
    (tmp_path / "parts" / "closures.odl").write_text(FILES["parts/closures.odl"], encoding="utf-8")
    (tmp_path / "carton.odl").write_text(MAIN, encoding="utf-8")
    run = subprocess.run([sys.executable, "-m", "odl_lang", "resolve", str(tmp_path / "carton.odl")],
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout)["valid"]


def test_a_non_ascii_import_path_is_read_as_written():
    main = MAIN.replace('"parts/closures.odl"', '"부품/closures.odl"')
    assert resolve(main, files={"부품/closures.odl": FILES["parts/closures.odl"]})["valid"]


def test_a_drawing_tolerance_does_not_leak_into_the_next_resolve():
    from odl_lang import geometry
    sleeve = (ROOT / "examples" / "00-sleeve.odl").read_text(encoding="utf-8")
    loose = sleeve.replace("{", "{\n  drawing { tolerance: 1mm }", 1)
    assert "tolerance: 1mm" in loose
    resolve(loose)
    assert geometry.TOL == 0.01
