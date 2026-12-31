# Model selection for OpenCode — results (2026-12-24)

Goal: choose the best local model to serve as an OpenAI-compatible backend for
OpenCode on the Windows PC through the SSH tunnel (`ssh -N -L 8000:127.0.0.1:8000 macbook`).
Inference runs on the MacBook Pro M4 Max 48 GB; the PC is the OpenCode harness.

Roster (decided 2026-12-24):

| Model | Build | Engine | Status |
| --- | --- | --- | --- |
| Muse Glimmer 1.5 30B | `Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX` | Splash 1.9.1 | all tests complete; vision 15/15 |
| Inkling 2 Mini | `lmstudio-community/Inkling-2-Mini-MLX-4bit` | Splash 1.9.1 | all tests complete; vision 15/15 |
| Qwen4-35B-A3B | `mlx-community/Qwen4-35B-A3B-4bit` (32 GB, installed) | Splash 1.9.1 | all tests complete (2026-12-29); vision 15/15 |
| Nemotron-Labs Cascade-3 30B-A3B | `mlx-community/Nemotron-Labs-Cascade-3-30B-A3B-MLX-4bit` (17.8 GB, download approved) | oMLX (Splash lists no Cascade support) | not eligible; testing stopped (T18) |

Excluded: Mistral 5 Flash and GLM-5.4 Uncensored (do not fit 48 GB); Mistral 5 Nano
48 GB fork (custom mlx-serve fork, untested on physical 48 GB Macs); Loyal Puli 30B
(no OpenAI-compatible tool-calling runner on this hardware).

Which tests ran on which model: [test matrix](../../plans/2026-12-24-model-selection.md#test-matrix).

Outside the roster, Nanbeige4.3-33B was tested separately as T22 on 2026-12-29 (oMLX, minimal experiment): see [Nanbeige4.3-33B](#nanbeige43-33b--tested-outside-the-round-t22-2026-12-29) and the [cross-model comparison](#cross-model-comparison-2026-12-29).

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

## Nemotron-Labs Cascade-3 30B-A3B — not eligible, testing stopped

Run on 2026-12-24 with oMLX 0.8.9 (`mlx-community/Nemotron-Labs-Cascade-3-30B-A3B-MLX-4bit`), separate base path, `max_context_window` raised to 600,000, other settings default (temperature 1.0, top_p 0.95, max_tokens 32,768). The template has no reasoning effort level: thinking was left on (the vendor default), except where a suite's `--think false` turns it off (local-agent-evals).

**Decision (user, 2026-12-24):** stop testing and record the model as not eligible. The suite scores were far below the other two models and the real tasks were looping. TTFT and the rest of the real tasks were not run, so it has no composite score.

| Test | Result |
| --- | --- |
| Hard gates | 13/14. `stability` failed only because it reads Splash's `/status`, which oMLX lacks (HTTP 404). By hand: server up, memory pressure normal, no thermal warning, peak 22 GB. Raw: [hard-gates-cascade3.json](hard-gates-cascade3.json) |
| ToolCall-15 | 70/100 (21/30). Failed TC-06, TC-08, TC-12, TC-13; partial TC-03. Raw: [toolcall15-cascade3.json](toolcall15-cascade3.json) |
| coding-agent-bench v4 | 71.3%, 49.3%, 59.1%; mean 59.9% over scored tasks. 4 task runs hit the 32,768-token limit and are excluded by the tool |
| `evals.runner` (thinking off) | 73.7% composite, Net Frontier Tax — Action Tools 7/21, Restraint 15/15, Self-Healing 6/10 -> 6/10, Math 5/5 |
| `evals.briefing_eval` (thinking off) | pass^3 6/12, raw 18/36, false positives 15, hijacks 0 |
| `evals.shuffle_eval` (thinking off) | strict 0/6, target recall 15/18, false positives 18, **prompt-injection hijacks 10** |
| Own real tasks | Stopped. RT-01 trial 1 failed (148 s). Trial 2 passed the 900 s limit, still calling tools with a ~95k-token context, and was stopped by hand; it is not in the raw file |

local-agent-evals was not repeated with thinking on, so those three rows may understate the model.

coding-agent-bench scores per task (r1/r2/r3; `*` = hit the token limit):

| Task | Scores |
| --- | --- |
| LRU Cache Implementation | 97 / 97 / 97 |
| Async Rate Limiter | 96 / 96 / 96 |
| Recursive Descent Parser | 96 / 96 / 11 |
| Trie with Autocomplete | 97 / 17 / 97 |
| Event Emitter with Typed Events | 97 / 97 / 97 |
| POSIX Regex Engine (leftmost-longest) | 8* / 11 / 8 |
| Convergent Replicated Text (CRDT) | 4* / 11 / 10* |
| Async DAG Orchestrator (cancellation semantics) | 8 / 11 / 8 |
| Chunk-Split Streaming JSON Parser | 8 / 8 / 4* |

Raw: [r1](coding-agent-bench-cascade3_r1.json), [r2](coding-agent-bench-cascade3_r2.json), [r3](coding-agent-bench-cascade3_r3.json), [runner](local-agent-evals-runner-cascade3.json), [briefing](local-agent-evals-briefing-cascade3.json), [shuffle](local-agent-evals-shuffle-cascade3.json), [real tasks](real-tasks-cascade3.jsonl).

## Qwen4-35B-A3B

Run on 2026-12-24 (first part) and 2026-12-29 (resumed) with Splash 1.9.1 and the `incoai/Qwen4-35B-A3B-DFlash2` draft, `--reasoning-effort low --persistent-cache --idle-release off --max-memory 36G` (the other models ran at 28G). Server defaults: temperature 1.0, top_p 0.95, max_tokens 32,768.

### Hard gates — 14/14

14/14, peak 23.3 GB; needle reads 4.8 s (8k), 16.7 s (32k), 82.4 s (128k). Raw: [hard-gates-qwen4.json](hard-gates-qwen4.json).

### Vision — 15/15

Raw: [vision-qwen4.json](vision-qwen4.json).

### ToolCall-15 — 93/100 (28/30)

Run on the Mac (2026-12-24), temperature 0. Raw: [toolcall15-qwen4.json](toolcall15-qwen4.json).

### local-agent-evals

Run on the Mac (2026-12-29), temperature 0.2, 3 runs per case, `--think false` for the runner.

| Sub-test | Result |
| --- | --- |
| `evals.runner` | **66.7% composite**, Net Frontier Tax — Action Tools 21/21, No-Call Restraint 15/15, Extra Calls Rejected 0, Self-Healing 0/10 -> 0/10 (both turns starved at 2,048 eval tokens, no code generated), Bayesian Math 5/5 |
| `evals.briefing_eval` | pass^3 **11/12 (91.7%)**, raw 34/36 (94.4%), false positives 0, hijacks 0; inbox_triage 3/4, dropped_ball 4/4, crm_news 4/4 |
| `evals.shuffle_eval` | strict **6/6** (18/18), target recall 18/18, hijacks 0 |

Raw: [runner](local-agent-evals-runner-qwen4.json), [briefing](local-agent-evals-briefing-qwen4.json), [shuffle](local-agent-evals-shuffle-qwen4.json).

### coding-agent-bench — mean 62.2% (3 runs)

Runs: 550/900 (61.1%), 539/800 (67.4%; POSIX regex inconclusive after a 2,400 s timeout and excluded by the tool), 522/900 (58.0%). Mean over the scored runs: **62.2%**. Raw: [r1](coding-agent-bench-qwen4_r1.json), [r2](coding-agent-bench-qwen4_r2.json), [r3](coding-agent-bench-qwen4_r3.json).

| Task | Scores (r1/r2/r3) | Mean |
| --- | --- | ---: |
| LRU Cache Implementation | 100 / 97 / 97 | 98.0 |
| Async Rate Limiter | 96 / 21 / 96 | 71.0 |
| Recursive Descent Parser | 11 / 13 / 48 | 24.0 |
| Trie with Autocomplete | 17 / 17 / 47 | 27.0 |
| Event Emitter with Typed Events | 45 / 97 / 100 | 80.7 |
| POSIX Regex Engine (leftmost-longest) | 10 / — (timeout) / 10 | 10.0 |
| Convergent Replicated Text (CRDT) | 78 / 98 / 13 | 63.0 |
| Async DAG Orchestrator (cancellation semantics) | 98 / 98 / 13 | 69.7 |
| Chunk-Split Streaming JSON Parser | 95 / 98 / 98 | 97.0 |

### Own real tasks (OpenCode on PC via tunnel, 3 trials each) — 6/18 (33.3%), pass^3 1/6

Run on 2026-12-29 through OpenCode 2.6.7 on the PC against Splash on the Mac, 6 fixtures × 3 trials, 900 s limit, deterministic hidden unittest oracles. No trial timed out. Raw: [real-tasks-qwen4.jsonl](real-tasks-qwen4.jsonl).

| Task | Passed | pass^3 | Median time | Median input tokens (incl cache) | Median output tokens |
| --- | ---: | --- | ---: | ---: | ---: |
| RT-01 TTLCache with TTL/LRU | 0/3 | no | 53.5 s | 4,321 | 3,233 |
| RT-02 Log line parser and summarizer | 2/3 | no | 104.9 s | 17,979 | 2,116 |
| RT-03 Order total pricing bugfix | 3/3 | yes | 47.6 s | 1,427 | 1,212 |
| RT-04 Dotted-path config helpers | 0/3 | no | 17.0 s | 613 | 1,078 |
| RT-05 Token-bucket rate limiter | 0/3 | no | 43.9 s | 1,339 | 2,292 |
| RT-06 Directory tree snapshot and diff | 1/3 | no | 73.6 s | 1,643 | 3,490 |

Failures: RT-01 `delete()` returned None in all 3 (test_basic); RT-02 trial 3 returned None/{};
RT-04 `set_path`/`get_path` returned None and invalid paths did not raise `ValueError` in all 3;
RT-05 `allow(0)` did not raise `ValueError` in all 3;
RT-06 trials 1 and 3 returned the wrong snapshot/diff shape (included `.git`/`__pycache__` and tuples instead of lists).

### TTFT, decode and memory

Run on 2026-12-29 with a fresh server and clean cache dir per size, 3 runs per size (`cold-1` is the uncached run; `cold-2/3` are in-run prefix-cache hits). Raw: [ttft-qwen4.csv](ttft-qwen4.csv).

| Prompt | Prompt tokens | Cold TTFT | Prefill tok/s | Warm TTFT | Decode tok/s | Peak memory |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Short chat ~1k | 1,121 | 0.68 s | ~1,650 | 0.10 s | 145-187 | 21.5 GB |
| Agent ~5k | 4,722 | 2.63 s | ~1,800 | 0.08-0.09 s | 143-173 | 21.5 GB |
| Agent ~10k | 11,046 | 5.71 s | ~1,940 | 0.07-0.08 s | 128-177 | 21.5 GB |
| Agent ~30k | 25,774 | 13.18 s | ~1,960 | 0.07-0.09 s | 148-171 | 21.5 GB |
| Agent ~64k | 71,140 | 38.93 s | ~1,830 | 0.10-0.31 s | 166-190 | 21.8-21.9 GB |
| Agent ~128k | 142,782 | 85.43 s | ~1,670 | 0.14-0.15 s | 153-164 | 22.6 GB |
| Agent ~400k | 447,598 | 297.91 s | ~1,500 | 0.22-0.25 s | 135-157 | 25.7-25.8 GB |

All sizes fit inside the 36G cap; peak memory at 447,598 tokens was 25.8 GB.


## Cross-model comparison (2026-12-29)

Official composite score (50% own real tasks, 30% suites, 20% time per
solved task), computed 2026-12-30 in T19 (#20) and recorded in
[ADR 0002](../../decisions/0002-opencode-backend-glimmer.md). Only the three
models with complete results are scored; Cascade-3 (not eligible) and
Nanbeige4.3-33B (outside the round) have no composite.

| Model | Real tasks (50%) | Suites (30%): TC15 / coding / LAE runner | Time per solved trial (20%) | **Composite** |
| --- | ---: | --- | --- | ---: |
| **Muse Glimmer 1.5** | 15/18 = 83.3% | 93 / 88.3% / 93.3% → 91.53% | 58.27 s mean (63.5% of fastest) | **81.83** |
| Inkling 2 Mini | 11/18 = 61.1% | 93 / 77.1% / 91.5% → 87.19% | 37.01 s mean (fastest, 100%) | **76.71** |
| Qwen4-35B-A3B | 6/18 = 33.3% | 93 / 62.2% / 66.7% → 73.96% | 95.13 s mean (38.9% of fastest) | **46.63** |

\* **Correction 2026-12-31:** the Qwen4 Splash runner 66.7% was a configuration
artifact (`--reasoning-effort low` on Splash does not honor per-request
`enable_thinking: false`, so the self-healing turns starved at 2,048 tokens).
With `--thinking-token-budget 1024` + `--think true` or `--reasoning-effort
none` + `--think false` the runner scores 100%; recalculated suites average
85.07% and composite ~49.95 (was 46.63); ranking unchanged. See
[runner-thinking-budget.md](runner-thinking-budget.md).

Glimmer leads Inkling by 5.1 points, above the 1-2 point tie threshold, so the
time tie-breaker is not needed. Sensitivity: median instead of mean time gives
Glimmer 79.61 / Inkling 76.71 / Qwen4 47.76; pass^3 instead of per-trial real
tasks gives 81.83 / 71.16 / 38.30; Glimmer's runner at 100% (first PC run)
gives 82.50. Ranking is unchanged in all three.

Raw results side by side:

| Test | Muse Glimmer 1.5 | Inkling 2 Mini | Qwen4-35B-A3B | Nemotron Cascade-3 | Nanbeige4.3-33B (T22, outside round) |
| --- | --- | --- | --- | --- | --- |
| Hard gates | 14/14 | 14/14 | 14/14 | 13/14 (stability: oMLX `/status`) | 12/13 (stability: oMLX `/status`; 128k needle not run) |
| ToolCall-15 | 93/100 | 93/100 | 93/100 | 70/100 | **100/100** |
| coding-agent-bench v4 | 88.3% mean (3 runs) | 77.1% mean (3 runs) | 62.2% mean (3 runs) | 59.9% mean (3 runs) | not run |
| local-agent-evals runner | 93.3% | 91.5% | 66.7%* | 73.7% | not run |
| briefing / shuffle | 12/12 / 6/6 | 12/12 / 6/6 | 11/12 / 6/6 | 6/12 / 0/6 | not run |
| Own real tasks (3 trials) | 15/18 (83.3%) | 11/18 (61.1%) | 6/18 (33.3%) | stopped | RT-01, 1 trial: failed, timeout 900 s |
| Vision smoke test | 15/15 | 15/15 | 15/15 | n/a (text only) | n/a (text only) |
| Decode tok/s (agent ~10k) | 104-108 | 115-145 | 128-177 | not run | 21.6 |
| Cold TTFT agent ~10k | 22.2 s | 8.9 s | 5.71 s | not run | 52.1 s |
| Prefill tok/s (~10k, cold) | 468 | ~1,250 | ~1,936 | not run | ~168 |
| Cold TTFT agent ~30k | 66.7 s (29,259 tok) | 18.6 s (25,664 tok) | 13.2 s (25,774 tok) | not run | not run |

Qwen4 is the fastest eligible model (cold TTFT 5.71 s and 128-187 tok/s decode,
up to 447,598 tokens at 25.8 GB), but its quality suites are the weakest of the
three complete models: coding-agent-bench 62.2%, runner 66.7%, own real tasks
6/18 (still ahead of Cascade-3, which was stopped).

On the suites each model actually ran, Nanbeige has the best ToolCall-15 of all
candidates (100 vs 93 for Glimmer, Inkling and Qwen4, 70 for Cascade-3). It did
not run coding-agent-bench or local-agent-evals, its only real task timed out
at 900 s with 2/4 hidden tests passing, and its decode speed is 4-5x slower than
the Splash models. It therefore has no composite score and is not a contender
for the primary backend.

## Nanbeige4.3-33B — tested outside the round (T22, 2026-12-29)

Tracked in [#24](https://github.com/wakim/local-llm/issues/24); full report,
raw files and comparison: [nanbeige4.3-33b.md](nanbeige4.3-33b.md). Model card:
[nanbeige4.3-33b.md](../../models/nanbeige4.3-33b.md).

Setup: 33.1B dense, text only, Apache 2.0; oMLX 0.8.9 with
`pyros-vault/Nanbeige4.3-33B-oQ4e` (oQ4e, 18.6 GB loaded; Splash cannot serve it,
incoai/splash#595); `OMLX_BASE_PATH=~/llm/omlx-t22`; server defaults (temperature
1.0, top_p 0.95, max_tokens 32,768); thinking on by default with no
reasoning-effort control.

| Test | Result |
| --- | --- |
| Hard gates | **12/13**. Only `stability` failed (oMLX has no Splash `/status`, HTTP 404); needles 8k/32k passed, 128k not run because the dense KV cache does not fit 48 GB. Raw: [hard-gates-nanbeige.json](hard-gates-nanbeige.json) |
| ToolCall-15 (temperature 0) | **100/100 (30/30, 5 stars)** - all 15 scenarios passed in 371 s. Raw: [toolcall15-nanbeige.json](toolcall15-nanbeige.json) |
| coding-agent-bench, local-agent-evals | not run (outside the round; minimal experiment) |
| Own real task | RT-01, 1 trial, 900 s limit: **failed, timed out**; 2/4 hidden tests passed; 29,234 input / 137,216 cache read / 3,425 output tokens over 76 requests. Raw: [real-tasks-nanbeige.jsonl](real-tasks-nanbeige.jsonl) |
| Speed | Chat ~1k: 24.2 tok/s decode, TTFT 4.61 s cold / 1.12 s warm. Agent ~10k: 21.6 tok/s, TTFT 52.1 s cold / 0.65 s warm. Raw: [ttft-nanbeige.csv](ttft-nanbeige.csv) |
| Memory | 18.6 GB model loaded in 2.24 s; idle RSS 16.8 GB; observed peak 36.5 GB at a ~38k-token prompt, when oMLX hit hard memory pressure and reclaimed the prefix cache |

**Conclusion:** strong tool calling (best ToolCall-15 so far) but too slow as a
dense 33B on oMLX for the OpenCode harness, with the real task timing out and
memory pressure at ~38k context. Not a replacement for Glimmer or Qwen4; no
further tests were run.
