"""Write a release version into the Python package, in the form Python accepts.

The release workflow gives a semantic version: 0.5.0, or 0.5.0-next.3 on development.
PEP 440 has no "next", so a prerelease becomes a development release: 0.5.0.dev3.
The version goes into validator/pyproject.toml and `__version__` of odl_lang. The files
are changed only in the release build, never committed.
"""
import re
import sys
from pathlib import Path

VALIDATOR = Path(__file__).resolve().parents[1] / "validator"
FILES = {
    VALIDATOR / "pyproject.toml": r'(?m)^version = "[^"]*"$',
    VALIDATOR / "odl_lang" / "__init__.py": r'(?m)^__version__ = "[^"]*"$',
}


def pep440(version: str) -> str:
    m = re.fullmatch(r"(\d+\.\d+\.\d+)(?:-next\.(\d+))?", version)
    if not m:
        raise SystemExit(f"not a release version: {version}")
    return m[1] if m[2] is None else f"{m[1]}.dev{m[2]}"


def main() -> None:
    version = pep440(sys.argv[1])
    for path, pattern in FILES.items():
        text = path.read_text()
        key = "version" if path.suffix == ".toml" else "__version__"
        new, n = re.subn(pattern, f'{key} = "{version}"', text)
        if n != 1:
            raise SystemExit(f"no {key} line in {path}")
        path.write_text(new)
    print(version)


if __name__ == "__main__":
    main()
