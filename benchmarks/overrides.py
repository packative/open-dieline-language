"""Translate a dimension request to a JSON parameter map for a known template."""

import json
import sys
from pathlib import Path
from statistics import mean

import odl_lang

ROOT = Path(__file__).resolve().parents[1]


def jobs():
    for path in sorted((ROOT / "examples").glob("*.odl")):
        source = path.read_text(encoding="utf-8")
        params = odl_lang.resolve(source)["design"].get("parameters", {})
        if not params:
            continue
        labels = {"L": "length", "W": "width", "H": "height", "D": "depth"}
        keys = [k for k in labels if k in params]
        mapping = ", ".join(f"{labels[k]}={k}" for k in keys)
        for i in range(10):
            key = keys[i % len(keys)]
            size = int(params[key]["value"]) + i + 1
            request = f"Set the {labels[key]} of {path.stem} to {size} mm."
            prompt = (
                f"Parameter keys: {mapping}. {request} Return only a JSON object "
                "with the one changed parameter key and its numeric value in mm. "
                'Example for width 80: {"W":80}. No Markdown.'
            )
            yield {"id": f"{path.stem}-{i}", "format": "params", "prompt": prompt}, source, {key: size}


def verify(filename):
    from tools.agents.server import odl_update_parameters

    results = []
    with open(filename) as f:
        for (job, source, expected), line in zip(jobs(), f, strict=True):
            r = json.loads(line)
            if (r["id"], r["format"]) != (job["id"], job["format"]):
                raise ValueError("unexpected response order")
            reference = odl_lang.resolve(source, expected)
            if not reference["valid"]:
                raise ValueError((job["id"], reference["diagnostics"]))
            try:
                override = json.loads(r["answer"])
            except ValueError:
                override = None
            valid = False
            if override == expected:
                actual = odl_update_parameters(source, override)["resolved"]
                valid = actual["valid"] and odl_lang.to_dxf(actual) == odl_lang.to_dxf(reference)
            if not valid:
                print("miss", r["id"], "expected", expected, "received", override)
            results.append((valid, r))
    print("passes", sum(ok for ok, _ in results), "of", len(results))
    for key in ["input", "output", "seconds"]:
        print(key, "mean", mean(r[key] for _, r in results))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        for job, _, _ in jobs():
            print(json.dumps(job))
    else:
        sys.path.insert(0, str(ROOT))
        verify(sys.argv[1])
