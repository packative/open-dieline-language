"""The release version follows the language version (tools/release_version.py)."""
import importlib.util
from pathlib import Path

import pytest

import odl_lang

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("release_version", ROOT / "tools" / "release_version.py")
rv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rv)


def test_language_version_is_the_package_version():
    assert ".".join(map(str, rv.language_version())) == odl_lang.VERSION


@pytest.mark.parametrize("last, language, expected", [
    ("0.4.0", (0, 5), "minor"),
    ("0.4.3", (0, 5), "minor"),
    ("0.5.0-next.2", (0, 5), ""),
    ("0.5.0", (0, 5), ""),
    ("0.5.7", (1, 0), "major"),
])
def test_bump(last, language, expected):
    assert rv.bump(last, language) == expected


def test_bump_rejects_a_language_version_behind_the_last_release():
    with pytest.raises(SystemExit):
        rv.bump("0.6.0", (0, 5))


@pytest.mark.parametrize("version", ["0.5.0", "0.5.4", "0.5.1-next.3", "v0.5.0"])
def test_verify_accepts(version):
    rv.verify(version, (0, 5))


@pytest.mark.parametrize("version", ["0.6.0", "0.4.9", "1.5.0", "0.5"])
def test_verify_rejects(version):
    with pytest.raises(SystemExit):
        rv.verify(version, (0, 5))
