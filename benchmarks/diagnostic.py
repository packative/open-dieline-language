"""Post-hoc sensitivity test. This does not change the strict score."""

import json
import re
from pathlib import Path

from score import grade
from tasks import cases

tasks = dict(cases())
for line in Path("retry.jsonl").read_text().splitlines():
    row = json.loads(line)
    if row["format"] == "odl":
        length, width, height, sides = tasks[row["id"]]
        goal = (length + 10, width, height, sides)
        patched = re.sub(r"(?m)^design ", "odl 0.6\\ndesign ", row["answer"], count=1)
        print(row["id"], grade("odl", row["answer"], goal), grade("odl", patched, goal))
