# ODL-Bench 0.1

How much text does one drawing take? Can a small model resize it?
These are separate experiments. The source revision is `99220d989c3e379c9985811f6d7a32e5c42c90cb`.

## Complete files

[All 100 measurements](comparison.csv) cover ten public parametric designs. Each uses
its default and nine increases of 1 to 9 mm to its first length parameter. The solved
profile has no parameters and is excluded. These are correlated variants of ten designs.
They provide no evidence about performance on unseen structural families.

| Representation | o200k_base | cl100k_base | UTF-8 bytes |
|---|---:|---:|---:|
| Reference DXF | 257,190 | 260,600 | 366,430 |
| DXF entities only | 172,902 | 176,222 | 263,995 |
| Complete ODL | 99,480 | 102,230 | 320,520 |
| Compact SVG | 46,935 | 46,755 | 81,285 |

Using the ratio of sums, ODL used 61.32% fewer tokens than reference DXF and
42.46% fewer than stripped DXF under o200k_base. It was smaller in 100 and 80
cases respectively. Compact SVG used fewer tokens in all 100 cases.
ODL carries parameters, material and folding instructions where present.
The drawing baselines convey flat geometry. These counts exclude prompts and inference.

The processor exports DXF with annotations off. The stripped variant keeps the
entities section, removes field padding and assumes millimetres. Compact SVG groups
paths by layer, uses H and V and splits circular arcs at most every 120 degrees.
The harness reads both DXFs independently and checks the SVG layer, endpoints and
midpoint of each segment within 0.001 mm against the export. This checks conversion
consistency. It cannot establish manufacturability or detect a shared processor defect.

**Repeated sizes.** Sending each default ODL once and then nine compact JSON
overrides per design took 10,398 tokens under o200k_base and 10,673 under cl100k_base.
The harness checks byte-identical DXF from each override and its edited source.
This scenario assumes stored programs. Other parameterized systems can also reuse
source. Transport, cache management and model instructions are excluded.

## Known-template parameter requests

The model received the template identifier, dimension mapping, one example and one
requested size. The task rotates through available L, W, H and D keys, increasing
a default by 1 to 10 mm. The model had to emit a JSON object with one numeric value.
The scorer compares that object to the expected override, calls the local MCP tool
function directly, checks validity and compares DXF against a reference evaluation.

**98/100 passed on the first attempt.** Both misses assigned height to length on the
regular slotted container. The mean request took 76.41 input and 7.61 output tokens.
The test assumes the correct template is already selected. It measures neither tool
selection nor new design generation. [Raw responses](overrides.jsonl)

## Whole-file edits

Five straight-sided blanks each require changing the base length from 100 to
110 mm. The first prompt gives the instruction before the file. Every first
attempt failed, so the second prompt puts the instruction last and adds a hint.
The retry receives the original source again. One fenced block is extracted if present.
Each answer must reproduce the expected multiset of CUT and CREASE segments,
including multiplicity, rounded to 0.001 mm. The geometry oracle uses shared
rectangle edges. Equivalent drawings with different segment splits can fail.

| Format | First | After retry | Input + output tokens including retries |
|---|---:|---:|---:|
| ODL | 0/5 | 0/5 | 2,624 |
| Python rectangle subset | 0/5 | 5/5 | 2,078 |
| SVG | 0/5 | 0/5 | 4,717 |
| DXF | 0/5 | 0/5 | 8,255 |

The Python subset accepts assignments and rect(x,y,width,height) calls. Shared
edges become creases. The scorer parses syntax without executing generated code.
This is a compact task-specific baseline with the same edge convention as the
oracle. The SVG subset accepts straight paths by layer and the DXF subset accepts
LINE entities. ODL must resolve and export successfully.

**Post-hoc diagnostic.** Each ODL retry omitted the version declaration.
Restoring only the missing line gave 5/5 correct drawings. Run `python diagnostic.py`
in this directory to inspect this separately. The strict result remains 0/5.

The [attempts](pilot.csv), [first responses](first.jsonl) and [retries](retry.jsonl)
include failures. Zero passes means cost per pass is undefined. The successful
Python subset used 415.6 tokens per pass. Timings measure local prompt evaluation
and decoding, excluding weight loading. Some runs shared CPU time. No hosted
billing rates or comparative latency claims are inferred.

For calibration, 20 sizes across five layouts yield 100 deterministic target
edits. All 400 reference files pass the scorer. Their o200k_base totals are
3,780 for the Python subset, 7,820 for ODL, 14,700 for SVG and 29,080 for DXF.
Only the first five layouts at one size underwent whole-file model inference.

## Reproduce without model weights

From the repository root with Python 3.12 in a fresh environment, run

```sh
python -m pip install pytest ./validator -r tools/agents/requirements.txt -r benchmarks/requirements.txt
sh benchmarks/verify.sh
```

The first run downloads encoding data. The script rebuilds both CSVs in a temporary
directory, compares them with the snapshots and replays the recorded responses.

## Repeat local inference

The run used a 0.6B instruction model in Q4_K_M format with SHA-256
`ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a`.
The commands below reconstruct the same weights from pinned data packages.
Use a clean temporary checkout on x86-64 Linux with Node 24. The runner uses four
CPU threads, context 4096, greedy decoding, seed 42 and a 768-token output limit.
The chat framing and disabled reasoning prefix are in infer.mjs. Each request starts
with an empty history. Hardware and runtime changes can affect generated tokens.

```sh
cd benchmarks
npm install --no-save --ignore-scripts --omit=optional node-llama-cpp@3.22.4 @node-llama-cpp/linux-x64@3.22.4 tripilot-model-qwen@0.1.0-alpha.1
work=$(mktemp -d)
for n in 1 2 3 4 5; do
  cat "node_modules/tripilot-model-qwen-part-$n/artifacts/weights.part"
done > "$work/model.gguf"
echo "ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a  $work/model.gguf" | sha256sum -c - || exit 1
python tasks.py > "$work/prompts"
python tasks.py --retry > "$work/retries"
head -20 "$work/prompts" | node infer.mjs "$work/model.gguf" > "$work/first"
head -20 "$work/retries" | node infer.mjs "$work/model.gguf" > "$work/retry"
python score.py "$work/first" "$work/retry"
python overrides.py | node infer.mjs "$work/model.gguf" > "$work/params"
python overrides.py "$work/params"
```

For a larger run, remove both head filters. The scorer counts retries only for
failed first attempts. Use isolated processes and resource limits for untrusted
submissions. The checked-in replay uses the recorded answers only.
