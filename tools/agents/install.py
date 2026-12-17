"""Install a self-contained reference bundle into a selected skills directory."""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def install(directory: Path):
    target = directory / "odl"
    target.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(ROOT / "skills/odl/SKILL.md", target / "SKILL.md")
    shutil.copyfile(ROOT / "LICENSE", target / "LICENSE")
    refs = target / "references"
    (refs / "examples").mkdir(parents=True)
    shutil.copyfile(ROOT / "docs/agents/spec-card.md", refs / "spec-card.md")
    for example in (ROOT / "examples").glob("*.odl"):
        shutil.copyfile(example, refs / "examples" / example.name)
    return target


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python tools/agents/install.py SKILLS_DIRECTORY")
    print(install(Path(sys.argv[1]).expanduser()))
