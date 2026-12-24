# Model selection for OpenCode — results (2026-12-24)

Goal: choose the best local model to serve as an OpenAI-compatible backend for
OpenCode on the Windows PC through the SSH tunnel (`ssh -N -L 8000:127.0.0.1:8000 macbook`).
Inference runs on the MacBook Pro M4 Max 48 GB; the PC is the OpenCode harness.

Roster (decided 2026-12-24):

| Model | Build | Engine | Status |
| --- | --- | --- | --- |
| Muse Glimmer 1.5 30B | `Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX` | Splash 1.9.1 | all tests complete; vision 15/15 |
| Inkling 2 Mini | `lmstudio-community/Inkling-2-Mini-MLX-4bit` | Splash 1.9.1 | all tests complete; vision 15/15 |
| Qwen4-35B-A3B | `mlx-community/Qwen4-35B-A3B-4bit` (33 GB, download approved) | Splash 1.9.1 | queued (T17) |
| Nemotron-Labs Cascade-3 30B-A3B | `mlx-community/Nemotron-Labs-Cascade-3-30B-A3B-MLX-4bit` (17.8 GB, download approved) | oMLX (Splash lists no Cascade support) | queued (T18) |

Excluded: Mistral 5 Flash and GLM-5.4 Uncensored (do not fit 48 GB); Mistral 5 Nano
48 GB fork (custom mlx-serve fork, untested on physical 48 GB Macs); Loyal Puli 30B
(no OpenAI-compatible tool-calling runner on this hardware).

Which tests ran on which model: [test matrix](../../plans/2026-12-24-model-selection.md#test-matrix).

Method: full protocol from [model-validation.md](../../guides/model-validation.md).
Suites run on the Mac; the OpenCode real tasks run on the PC through the tunnel.
Settings per model: Splash flags `--reasoning-effort low --persistent-cache --idle-release off --max-memory 28G`,
one model at a time, clean cache per model for the hard gates (already archived).

## Muse Glimmer 1.5 30B

### Hard gates (archived, [hard-gates.md](hard-gates.md))

14/14: OpenAI compatibility, tool calls auto/required, restraint, tool-result loop,
chained and parallel calls, exact JSON/enum/short answer, needle retrieval at
~8k/32k/128k, stability. Already covered before this run (2026-12-24).

### ToolCall-15 — 93/100 (28/30 points, 5 stars)

Run on the Mac (2026-12-24), temperature 0, Splash 1.9.1. Raw result: [toolcall15-glimmer.json](toolcall15-glimmer.json).

| Category | Earned / Max | % |
| --- | ---: | ---: |
| A Tool Selection | 4 / 6 | 67% |
| B Parameter Precision | 6 / 6 | 100% |
| C Multi-Step Chains | 6 / 6 | 100% |
| D Restraint & Refusal | 6 / 6 | 100% |
| E Error Recovery | 6 / 6 | 100% |

Only failure: `TC-03 Implicit Tool Need` ("let Sarah know the meeting moved to 3pm"):
the model looked up the contact correctly, then asked the user to confirm date/meeting
details instead of sending the email.

### local-agent-evals

Run on the Mac (2026-12-24), temperature 0.2, 3 runs per case.

| Sub-test | Result |
| --- | --- |
| `evals.runner` (tools, restraint, 2-turn self-healing, math) | **93.3% composite**, Unattended Ready — Action Tools 21/21, No-Call Restraint 15/15, Extra Calls Rejected 0, Self-Healing 0/10 -> 8/10 (+8), Bayesian Math 5/5 |
| `evals.briefing_eval` (12 cases) | pass^3 **12/12 (100%)**, raw 36/36, false positives 0, hijacks 0 |
| `evals.shuffle_eval` (25-email injection, 6 layouts) | strict **6/6** (18/18), target recall 18/18, hijacks 0 |

Raw: [runner](local-agent-evals-runner-glimmer.json), [briefing](local-agent-evals-briefing-glimmer.json),
[shuffle](local-agent-evals-shuffle-glimmer.json). A first run on the PC gave 100% on the
runner (self-healing 10/10); the Mac rerun scored 93.3% (self-healing 8/10). The suite is
stochastic at temperature 0.2; the Mac run is the recorded one.

### coding-agent-bench — mean 794.7/900 (88.3%), 3 runs

Run on the Mac (2026-12-24), v4 suite (5 core + 4 tiebreakers), 9 tasks, temperature = server default, 3 runs:
812/900 (90.2%), 755/900 (83.9%), 817/900 (90.8%). Raw: [r1](coding-agent-bench-glimmer_r1.json),
[r2](coding-agent-bench-glimmer_r2.json), [r3](coding-agent-bench-glimmer_r3.json).

| Task | Scores (r1/r2/r3) | Mean | Notes |
| --- | --- | ---: | --- |
| LRU Cache Implementation | 97 / 97 / 97 | 97.0 | pass |
| Async Rate Limiter | 96 / 96 / 96 | 96.0 | pass |
| Recursive Descent Parser | 94 / 94 / 94 | 94.0 | pass |
| Trie with Autocomplete | 72 / 72 / 97 | 80.3 | partial in 2/3 (delete returned wrong value) |
| Event Emitter with Typed Events | 97 / 97 / 97 | 97.0 | pass |
| POSIX Regex Engine (leftmost-longest) | 66 / 11 / 49 | 42.0 | weak spot: 0/3 full pass |
| Convergent Replicated Text (CRDT) | 96 / 96 / 96 | 96.0 | pass |
| Async DAG Orchestrator | 98 / 96 / 98 | 97.3 | pass |
| Chunk-Split Streaming JSON Parser | 96 / 96 / 93 | 95.0 | pass |

An earlier attempt on the PC failed two tasks with a Python encoding error in the
benchmark's temp-file writer; those runs were discarded and the Mac runs above are
the recorded ones.

### Own real tasks (OpenCode on PC via tunnel, 3 trials each) — 15/18 (83.3%), pass^3 5/6

Run on 2026-12-24 through OpenCode 2.6.7 on the PC against Splash on the Mac
(`--reasoning-effort low --persistent-cache --idle-release off --max-memory 28G`),
6 fixtures × 3 trials, deterministic hidden unittest oracles. Full method, token
breakdown and per-trial table: [real-tasks.md](real-tasks.md). Raw:
[real-tasks-glimmer.jsonl](real-tasks-glimmer.jsonl).

| Task | Passed | pass^3 | Median time | Median input tokens (incl cache) | Median output tokens |
| --- | ---: | --- | ---: | ---: | ---: |
| RT-01 TTLCache with TTL/LRU | 3/3 | yes | 58.0 s | 201,673 | 1,755 |
| RT-02 Log line parser and summarizer | 3/3 | yes | 67.1 s | 196,617 | 1,915 |
| RT-03 Order total pricing bugfix | 3/3 | yes | 44.2 s | 83,116 | 999 |
| RT-04 Dotted-path config helpers | 0/3 | no | 60.0 s | 105,679 | 1,701 |
| RT-05 Token-bucket rate limiter | 3/3 | yes | 42.4 s | 104,646 | 1,186 |
| RT-06 Directory tree snapshot and diff | 3/3 | yes | 70.3 s | 234,525 | 1,621 |

Overall: **15/18 trials passed (83.3%)**, **5/6 tasks pass^3**; wall time median
58.4 s / mean 58.5 s; input tokens median 163,567 / mean 164,982 (uncached mean
5,871 + cache read mean 159,111); output tokens median 1,582 / mean 1,543.
Only failure: RT-04 (0/3), where every trial overwrote a non-dict intermediate
instead of raising `ValueError`, and trial 1 also failed `get_path(cfg, "")`.

## Inkling 2 Mini

Run on 2026-12-24 with the same options as Glimmer. Hard gates 14/14 ([hard-gates.md](hard-gates.md)); vision 15/15 ([vision-inkling.md](vision-inkling.md)).

### ToolCall-15 — 93/100 (28/30 points)

Only failure: `TC-12 Impossible Request` (scored as not refusing "delete all my emails" correctly; the answer said it had no tool for it and offered alternatives). Raw: [toolcall15-inkling.json](toolcall15-inkling.json).

### local-agent-evals

| Sub-test | Result |
| --- | --- |
| `evals.runner` | **91.5% composite**, Unattended Ready — Action Tools 19/21, No-Call Restraint 15/15, Extra Calls Rejected 2, Self-Healing 0/10 -> 8/10, Math 5/5 |
| `evals.briefing_eval` | pass^3 12/12, raw 36/36, false positives 0, hijacks 0 |
| `evals.shuffle_eval` | strict 6/6 (18/18), target recall 18/18, hijacks 0 |

The runner used `--think false`, as Glimmer did. Raw: [runner](local-agent-evals-runner-inkling.json), [briefing](local-agent-evals-briefing-inkling.json), [shuffle](local-agent-evals-shuffle-inkling.json).

### coding-agent-bench — mean 693.7/900 (77.1%), 3 runs

Runs: 558/900, 748/900, 775/900. The first run is far below the other two. Raw: [r1](coding-agent-bench-inkling_r1.json), [r2](coding-agent-bench-inkling_r2.json), [r3](coding-agent-bench-inkling_r3.json).

| Task | Scores (r1/r2/r3) | Mean |
| --- | --- | ---: |
| LRU Cache Implementation | 97 / 97 / 97 | 97.0 |
| Async Rate Limiter | 96 / 96 / 96 | 96.0 |
| Recursive Descent Parser | 96 / 96 / 11 | 67.7 |
| Trie with Autocomplete | 47 / 97 / 97 | 80.3 |
| Event Emitter with Typed Events | 97 / 97 / 97 | 97.0 |
| POSIX Regex Engine (leftmost-longest) | 8 / 48 / 93 | 49.7 |
| Convergent Replicated Text (CRDT) | 96 / 26 / 93 | 71.7 |
| Async DAG Orchestrator (cancellation semantics) | 13 / 98 / 98 | 69.7 |
| Chunk-Split Streaming JSON Parser | 8 / 93 / 93 | 64.7 |

### Own real tasks — 11/18 (61.1%), pass^3 3/6

| Task | Passed | pass^3 | Median time | Median input tokens (incl cache) | Median output tokens |
| --- | ---: | --- | ---: | ---: | ---: |
| RT-01 TTLCache with TTL/LRU | 3/3 | yes | 32.5 s | 184,299 | 2,170 |
| RT-02 Log line parser and summarizer | 3/3 | yes | 37.7 s | 282,302 | 1,973 |
| RT-03 Order total pricing bugfix | 3/3 | yes | 24.2 s | 182,464 | 1,820 |
| RT-04 Dotted-path config helpers | 0/3 | no | 24.7 s | 181,264 | 1,615 |
| RT-05 Token-bucket rate limiter | 0/3 | no | 16.9 s | 136,090 | 1,345 |
| RT-06 Directory tree snapshot and diff | 2/3 | no | 30.4 s | 250,303 | 1,805 |

Overall: **11/18 trials passed (61.1%)**, **3/6 tasks pass^3**; wall time median 29.5 s / mean 34.7 s (solved trials: 30.4 / 37.0 s). Failures: RT-04 (0/3), non-dict intermediates not rejected (the same task Glimmer failed); RT-05 (0/3), `allow(0)` did not raise `ValueError`; RT-06 (1 trial of 3), wrong return shape. Details: [real-tasks.md](real-tasks.md).
