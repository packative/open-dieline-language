"""Write a release version into validator/pyproject.toml, in the form Python accepts.

The release workflow gives a semantic version: 0.5.0, or 0.5.0-next.3 on development.
PEP 440 has no "next", so a prerelease becomes a development release: 0.5.0.dev3.
The file is changed only in the release build, never committed.
"""
import re
import sys
from pathlib import Path

PYPROJECT = Path(__file__).resolve().parents[1] / "validator" / "pyproject.toml"


def pep440(version: str) -> str:
    m = re.fullmatch(r"(\d+\.\d+\.\d+)(?:-next\.(\d+))?", version)
    if not m:
        raise SystemExit(f"not a release version: {version}")
    return m[1] if m[2] is None else f"{m[1]}.dev{m[2]}"


def main() -> None:
    version = pep440(sys.argv[1])
    text = PYPROJECT.read_text()
    new, n = re.subn(r'(?m)^version = "[^"]*"$', f'version = "{version}"', text)
    if n != 1:
        raise SystemExit("no version line in validator/pyproject.toml")
    PYPROJECT.write_text(new)
    print(version)


if __name__ == "__main__":
    main()
