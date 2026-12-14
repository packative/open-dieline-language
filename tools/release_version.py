"""Tie the release version to the language version.

A release is vMAJOR.MINOR.PATCH, and MAJOR.MINOR is the language version: the `odl`
line of a program, `VERSION` in validator/odl_lang/__init__.py. Only PATCH comes from
the commit titles. The release workflow calls this script from .releaserc.json:

    python tools/release_version.py bump LAST    # step "analyze commits"
    python tools/release_version.py verify NEXT  # step "verify release"

`bump` prints `minor` (or `major`) when the language version is ahead of the last
release, so the first release of a language version is MAJOR.MINOR.0 whatever the
commit types; otherwise it prints nothing and the commit titles decide. `verify` fails
when the next version does not start with the language version.
"""
import re
import sys
from pathlib import Path

INIT = Path(__file__).resolve().parents[1] / "validator" / "odl_lang" / "__init__.py"


def language_version() -> tuple[int, int]:
    m = re.search(r'(?m)^VERSION = "(\d+)\.(\d+)"$', INIT.read_text())
    if not m:
        raise SystemExit(f"no VERSION line in {INIT}")
    return int(m[1]), int(m[2])


def major_minor(version: str) -> tuple[int, int]:
    m = re.match(r"v?(\d+)\.(\d+)\.\d+(?:-[0-9A-Za-z.-]+)?$", version)
    if not m:
        raise SystemExit(f"not a release version: {version!r}")
    return int(m[1]), int(m[2])


def bump(last: str, language: tuple[int, int]) -> str:
    """The release type the language version asks for, or "" if none."""
    released = major_minor(last)
    if language < released:
        raise SystemExit(f"language version {language[0]}.{language[1]} is behind the last release {last}")
    if language[0] > released[0]:
        return "major"
    if language[1] > released[1]:
        return "minor"
    return ""


def verify(next_version: str, language: tuple[int, int]) -> None:
    if major_minor(next_version) != language:
        raise SystemExit(
            f"release {next_version} does not match language version {language[0]}.{language[1]}: "
            f"a release is {language[0]}.{language[1]}.PATCH (CONTRIBUTING.md, Versioning)"
        )


def main() -> None:
    if len(sys.argv) != 3 or sys.argv[1] not in ("bump", "verify"):
        raise SystemExit("usage: release_version.py bump LAST | verify NEXT")
    command, version = sys.argv[1:]
    language = language_version()
    if command == "bump":
        print(bump(version, language))
    else:
        verify(version, language)


if __name__ == "__main__":
    main()
