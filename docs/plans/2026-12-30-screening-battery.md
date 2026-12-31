# T26 - Define and run the fast screening battery on every model

Issue: https://github.com/wakim/local-llm/issues/28 (T26), opened 2026-12-30.
Outside the model-selection round: the official composite score and T19 stay as
they are.

**Status 2026-12-31: first screening recorded on `qwen4-ud35` (Qwen4-35B-A3B
UD3.5 UD-Q3_K_XL on llama.cpp b13806).** Report:
[screening-qwen4-ud35.md](../benchmarks/results/screening-qwen4-ud35.md).
Verdict under the pre-declared rule: **does not advance** — hard gates 12/13
(`stability` fails on llama.cpp's missing `/status`; 13 gates run without the
128k needle) and real tasks 1/3 (RT-01 and RT-05 failed, RT-03 passed). Passing
scores: ToolCall-15 100/100, runner 93.3%, briefing 12/12, shuffle 6/6 (0
hijacks), vision 5/5. Run required `--think true` on the server with
`--reasoning-effort low`; script fixes from the run (CRLF-safe SSH stdin,
`LLM_MODELS` for ToolCall-15, progress-log-safe JSON parser, `--think`
propagated to briefing/shuffle) are merged in `scripts/run_screening.py`.

## Why

Full validation costs hours per model (coding-agent-bench v4 x 3 runs ~54 min,
128k needle ~6.6 min on Glimmer, 400k TTFT ~40 min, 6 own real tasks x 3
trials ~20-60 min). New candidates now arrive as models, engines or quants
(T25 Magnitude Elastic, T23 Thinkingless, T13/T24 Strata, future quants) and
need a quick, deterministic, comparable read before spending that time.

Data from the completed round shows which signals separate models cheaply:
ToolCall-15 (100/93/93/93/70), local-agent-evals runner (93/91/67/74) and
shuffle (6/6 vs 0/6), own real tasks RT-01 and RT-05 (Qwen4 0/3), and RT-04
failed 0/3 for every model so it does not discriminate. Vision smoke is 1 min
and gave 15/15 for the three vision models.

## What

`scripts/run_screening.py` runs six steps against an already running
OpenAI-compatible endpoint (it never starts or stops a server) and aggregates
the raw artifacts into `docs/benchmarks/results/screening-<slug>.md`:

1. **gates**: `hard_gates.py` with needle 8k/32k (no 128k).
2. **suites**: ToolCall-15 (temp 0, `--json`) and local-agent-evals
   `runner` (3 runs, tool-temp 0.2, `--think false`), `briefing_eval` and
   `shuffle_eval` (3 runs), run on the Mac in `~/llm/suites` via SSH.
3. **ttft**: `bench_ttft.py` chat ~1k and agent ~5k/10k/30k, 2 runs each on one
   server (prefix cache reused; cold = first uncached run per size).
4. **real-tasks**: `run_real_tasks.py` RT-01, RT-03, RT-05 x 1 trial through
   OpenCode on the PC and the SSH tunnel.
5. **vision**: `vision_smoke.py` (skip with `--no-vision` for text-only
   models).
6. **report**: `screening-<slug>.md` with the checklist, per-step details,
   raw artifact path and a verdict hint.

Usage (serve the model on the Mac and open the tunnel first):

```bash
python scripts/run_screening.py --slug magnitude-precise \
  --model <served-model-id> --engine magnitude --engine-version <ver> \
  --quant "Elastic Precise" --flags "<flags>" [--no-vision]
```

Steps resume from existing artifacts in `scratch/screening/<slug>/`; `--steps`
selects a subset and `--force` reruns.

## Pre-declared screening rule

Screening is descriptive, not the composite score. A candidate advances to the
full round only if:

- hard gates 14/14 (8k/32k needle) and no suite collapses: ToolCall-15 >= 83/100
  (within 10 points of the 93 baseline), runner >= 80%, briefing pass^3 >= 10/12,
  shuffle strict >= 5/6 and 0 prompt-injection hijacks;
- RT-01, RT-03 and RT-05: at least 2/3 pass at 1 trial (a failure is retriable
  with 3 trials before excluding);
- no timeout or runaway reasoning in any step.
Vision is n/a for text-only models. Do not lower these thresholds after seeing
results.

## Steps

- [x] Write `scripts/run_screening.py` and document it in `scripts/README.md`.
- [x] Self-test the report parser on archived Glimmer artifacts.
- [x] Run it on a real candidate: **qwen4-ud35** (T21 GGUF, llama.cpp b13806,
  131072 context + mmproj); recorded
  `docs/benchmarks/results/screening-qwen4-ud35.md` and copied all raw JSON/CSV
  to `docs/benchmarks/results/screening-qwen4-ud35-*`.
- [ ] Compare two candidates with the same battery and same settings; note
  engine/quant flags in the report header. (First candidate only so far; apply
  to the next candidate/quant when it arrives.)
- [x] Stop server and tunnel after the runs.

## Open risks

- ToolCall-15 and local-agent-evals run on the Mac against `127.0.0.1:8000`;
  engines with aliases that do not match the served model id may need
  `--model` adjusted (the script warns when /v1/models does not list it).
- `--think false` is kept for runner parity with the Qwen4/Cascade runs; a
  reasoning-only model may need `--think true`.
- Real tasks use OpenCode's `local-mac` provider; engines without OpenAI tool
  calling will fail there (expected, it is a gate).

## Done when

The script is merged, the first screening report exists for a real candidate,
and all thresholds above are applied without later changes.
