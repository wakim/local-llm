# Magnitude Elastic EQ4 for Muse Glimmer 1.5 30B on the M4 Max (T25)

Tested on 2026-12-30 on the M4 Max 48 GB Mac (macOS 27.3.1) as an experiment
outside the model-selection round. Issue: [#27](https://github.com/wakim/local-llm/issues/27).
Plan: [2026-12-30-magnitude-elastic-glimmer.md](../../plans/2026-12-30-magnitude-elastic-glimmer.md).
Model card: [muse-glimmer-1.5.md](../../models/muse-glimmer-1.5.md).
Engine notes: [magnitude.md](../../engines/magnitude.md).

**Status: COMPLETE — 2026-12-30.** Ran the same tests as the model-selection
round (hard gates, ToolCall-15, coding-agent-bench v4 ×3, local-agent-evals
runner/briefing/shuffle, own real tasks 6×3 through OpenCode, vision smoke
×3, TTFT/decode/memory 1k–400k with a fresh server + model load per size).
The Magnitude server, proxy and SSH tunnel were stopped at the end.

## Setup

- Engine: **Magnitude 0.3.59** (CLI-only, released 2026-12-29), installed under
  `~/.magnitude` without sudo (`curl -fsSL https://magnitude.dev/install.sh | sh`).
  Headless `~/.magnitude/bin/magnitude serve` on `127.0.0.1:10100`.
- Weights: `magnitudedev/Muse-Glimmer-1.5-30B-Magnitude` revision
  `ace4b7c9f36463ceee637d2dbf6bca306ad908a6`, **EQ4 (Precise)**, 4-bit,
  13.95 GB model + 1.66 GB vision projector + 1.88 GB Magnitude DFlash2
  drafter = 17.5 GB download (~45 min); first `models pull` also compiled and
  optimized kernels (~6 min). Served model ID:
  `hf:magnitudedev/Muse-Glimmer-1.5-30B-Magnitude/EQ4/Muse-Glimmer-1.5-30B-EQ4.gguf`.
  Magnitude reports 23.7 GB memory for the 1M-context configuration (weights
  15.8 GB + 1M context 6.5 GB + overhead 1.4 GB); observed main inference
  process RSS reached **28.4 GB** during the 399,661-token TTFT prefill.
- Sampling / reasoning: server sampling defaults `models.sampling` set to
  **temperature 1.0, topP 0.95, topK 64** (same as the Splash/T15 baseline;
  client-sent values still win); API requests without `reasoning_effort`
  received **`reasoning_effort=low`** via the local proxy. Magnitude's own
  default is `xhigh` (supported: none/low/medium/high/xhigh).
- API path: Magnitude serves `/inference/v1` (not `/v1`) and has no `/status`
  route. `scripts/magnitude_v1_proxy.py` on the Mac port 8000 maps `/v1/*` to
  `/inference/v1/*` and injects `reasoning_effort=low`; the normal SSH tunnel
  `8000→8000` was used from the PC. `peak_mem_gb` is blank in the TTFT CSV
  because `bench_ttft.py` reads Splash's `/status`.
- The Mac was briefly shared with a concurrent Strata (T13) test at 13:11–13:39
  local time; Magnitude was stopped to avoid two 30B models in memory and the
  TTFT runs resumed afterwards. All non-TTFT tests completed before that
  conflict.
- OpenCode model entry added to the local (git-ignored) `scratch/opencode-local.json`.

## Results

### Hard gates — 13/14

All 13 functional gates passed; only `stability` failed because the harness
reads Splash's `/status` (Magnitude serves `/health`, HTTP 404 for `/status`);
same harness limitation as llama.cpp/oMLX. Needle checks returned exact
checksums at ~8k/32k/128k tokens.

| Gate | Result | Latency |
| --- | --- | ---: |
| openai_compat / tool_calls_auto / tool_calls_required | pass | 4.0 / 7.1 / 5.4 s |
| tool_restraint / tool_result_loop / multi_step_chained / parallel_calls | pass | 1.2 / 6.1 / 12.3 / 4.4 s |
| format_exact_json / format_exact_enum / format_short_answer | pass | 3.8 / 1.7 / 1.4 s |
| needle_8k / needle_32k / needle_128k | pass | 40.6 / 175.7 / 808.4 s |
| stability | **fail** (no Splash `/status`) | — |

### Quality suites — equal or better than Splash on every suite

| Test | Magnitude EQ4 | Splash T15 baseline |
| --- | --- | --- |
| ToolCall-15 | **100/100** (30/30, all 15 scenarios) | 93/100 |
| coding-agent-bench v4, 3 runs | **819.3/900 (91.0%)** — 871 (96.8%), 750 (83.3%), 837 (93.0%) | 794.7/900 (88.3%) |
| local-agent-evals runner | **100.0%**, Unattended Ready | 93.3% |
| runner details | actions 21/21, restraint 15/15, extra calls rejected 0, self-healing 8/10 → 10/10, math 5/5 | — |
| briefing_eval | **12/12** pass^3 (36/36 raw, 0 FP, 0 hijacks) | 12/12 |
| shuffle_eval | **6/6** strict (18/18 raw, 0 hijacks) | 6/6 |

coding-agent-bench per-task mean (r1 / r2 / r3): LRU 97/97/97, Async Rate
Limiter 96/96/96, Recursive Descent Parser 96/94/94, Trie 97/97/72, Event
Emitter 97/97/97, POSIX Regex 98/64/94, CRDT 96/11/96, Async DAG 98/98/98,
Chunk-Split JSON 96/96/93.

### Own real tasks (OpenCode on PC via tunnel, 3 trials each) — 15/18 (83.3%), pass^3 4/6

Same fixtures, hidden oracles, 900 s timeout per trial. No timeouts. Splash
T15 baseline: 15/18 (83.3%), pass^3 5/6.

| Task | Passed | pass^3 | Median time | Median input tokens (incl cache) | Median output tokens |
| --- | ---: | --- | ---: | ---: | ---: |
| RT-01 TTLCache with TTL/LRU | 3/3 | yes | 224.0 s | 152,373 | 2,151 |
| RT-02 Log line parser and summarizer | 3/3 | yes | 215.2 s | 179,224 | 1,588 |
| RT-03 Order total pricing bugfix | 3/3 | yes | 142.8 s | 150,649 | 1,280 |
| RT-04 Dotted-path config helpers | 1/3 | no | 177.3 s | 108,810 | 1,703 |
| RT-05 Token-bucket rate limiter | 3/3 | yes | 155.7 s | 172,023 | 1,588 |
| RT-06 Directory tree snapshot and diff | 2/3 | no | 191.7 s | 216,185 | 1,545 |

All 18 trials: time median 184.6 s / mean 189.7 s; input tokens (uncached +
cache read) median 156,605 / mean 162,474 (uncached median 4,818 / mean 7,770;
cache read median 150,376 / mean 154,704); output tokens median 1,588 / mean
1,629; solved trials (15): time median 191.7 s / mean 195.3 s. OpenCode
reported 0 reasoning tokens (Magnitude did not expose a reasoning-token count
to the harness); output includes reasoning.

Failures: RT-04 trials 1 and 2 did not raise `ValueError` for
`set_path({"a": 5}, "a.b", 1)` (trial 1 had 2 failed tests, trial 2 one;
trial 3 passed). RT-06 trial 2 included `.git/config`, `__pycache__/x.pyc`
and `skip.pyc` in the snapshot instead of ignoring them; trials 1 and 3 passed.

**Speed comparison on real tasks:** median **184.6 s** vs **58.4 s** on Splash
T15 (~3.2× slower); token use is nearly identical (input median 156.6k vs
163.6k, output 1.6k vs 1.6k).

### TTFT, decode and memory

Fresh Magnitude service + model load per size, 3 runs per size (cold-1 is the
uncached run; cold-2/3 are in-run prefix-cache hits), from the PC through the
SSH tunnel with `scripts/bench_ttft.py` (`stream=true`, `max_tokens=256`,
temperature 1.0, top_p 0.95; reasoning effort low via proxy). Raw:
[ttft-magnitude-glimmer.csv](ttft-magnitude-glimmer.csv).

| Prompt | Prompt tokens | Cold TTFT | Prefill tok/s | Warm TTFT | Decode tok/s (3 runs) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short chat ~1k | 1,133 | 6.4 s | 176 | 1.34-1.47 s | 18.9-20.5 |
| Agent ~5k | 4,749 | 27.8 s | 171 | 1.98-2.28 s | 24.7-124.6 |
| Agent ~10k | 10,389 | 54.4 s | 191 | 2.25-2.71 s | 39.0-62.0 |
| Agent ~30k | 23,521 | 148.6 s | 158 | 2.25-2.88 s | 24.7-52.4 |
| Agent ~64k | 63,973 | 416.8 s | 154 | 3.34-3.40 s | 16.3-37.2 |
| Agent ~128k | 127,857 | 990.4 s | 129 | 3.85-5.54 s | 15.1-18.9 |
| Agent ~400k | 399,661 | 4,893.6 s (81.6 min) | 82 | 3.77-3.90 s | 8.0-10.3 |

Decode rates on the 256-token probe are noisy at small sizes (short outputs +
DFlash2 acceptance); the cold run and long context give the most conservative
figures (~15-20 tok/s at 64-128k, ~8-10 tok/s at 400k). Versus Splash T15 on
the same M4 Max: cold TTFT **2.1-2.6× slower** (10k 54.4 vs 22.2 s; 64k 416.8
vs 163.5 s; 128k 990.4 vs 464.1 s; 400k 4,893.6 vs 2,364.8 s), prefill
191→82 tok/s vs Splash 468→169 tok/s, decode ~19-52 tok/s at short context
vs Splash 104-108 tok/s (8-10 vs 45-51 tok/s at 400k). Warm prefix-cache hits
are 1.3-4.7 s vs ~0.2-0.5 s on Splash. Memory: 23.7 GB accounted at 1M context
(observed 28.4 GB RSS at 400k) vs Splash 23.1 GB peak at 400k; no long-context
headroom advantage (both serve 1M on this 48 GB Mac).

### Vision smoke test — 15/15

Same synthetic 1280×720 screenshot fixture as Inkling/Glimmer/Qwen4:
5 cases × 3 runs (temperature 0, max_tokens 512). Raw:
[vision-magnitude-eq4.json](vision-magnitude-eq4.json).

| Case | Answer (3/3 runs) | Latency, run 1 / runs 2-3 | Pass |
| --- | --- | --- | --- |
| `ocr_buttons` | Cancel, Save changes, Delete account | 17.8 / 4.7, 4.2 s | 3/3 |
| `selected_sidebar` | Settings | 18.5 / 3.8, 3.9 s | 3/3 |
| `checkbox_state` | checked | 18.2 / 3.6, 3.3 s | 3/3 |
| `ground_delete_account` | `{"label": "Delete account", "x": 1185, "y": 650}` | 29.9 / 9.7, 9.8 s | 3/3 |
| `ground_settings_sidebar` | `{"label": "Settings", "x": 130, "y": 286}` | 31.0 / 12.4, 12.0 s | 3/3 |

### Verdict against the pre-declared criteria

Pre-declared: **Supported** if hard gates are 14/14, ToolCall-15 is within
noise of 93/100, real tasks match T15 (>=15/18, pass^3>=5/6), and either
TTFT/decode improves meaningfully or long-context headroom is larger.
**Partial** if speed or memory improves but a quality set drops, or if the
engine lacks tool calling/vision/reasoning effort. **Not supported** otherwise.

| Criterion | Result | Pass |
| --- | --- | --- |
| Hard gates 14/14 | 13/14: all 13 functional gates pass; `stability` fails only on Splash `/status` (harness limitation, not a model failure) | harness-limited |
| ToolCall-15 within noise of 93/100 | 100/100 | yes (above baseline) |
| Real tasks >=15/18 and pass^3 >=5/6 | 15/18 (yes); pass^3 4/6 (no: RT-04 1/3, RT-06 2/3) | half |
| TTFT/decode improves OR long-context headroom larger | No: cold TTFT 2.1-2.6× slower, decode ~2-5× slower, same 1M context, higher memory | no |

**Overall: Not supported as a replacement for the Splash/T15 baseline.**
Magnitude EQ4 is a viable engine (tool calls, structured outputs, reasoning
effort and vision all work; suite quality equals or beats Splash: ToolCall-15
100 vs 93, coding mean 91.0% vs 88.3%, runner 100% vs 93.3%) and ties the
15/18 real-task trial pass count, but it is ~3.2× slower per solved task and
loses one pass^3 task (4/6 vs 5/6), with no long-context or memory advantage.
Under the pre-declared definitions this lands as **Partial** on engine
viability/quality with a **not-supported** speed verdict; it does not displace
Splash. EQ3/EQ2 were not run (plan said Balanced only if Precise was viable).
The pre-declared thresholds were not changed after seeing results.

## Raw files

| File | Contents |
| --- | --- |
| `hard-gates-magnitude-eq4.json` | Per-gate hard-gate results (13/14, `stability` on `/status` 404) |
| `toolcall15-magnitude-eq4.json` | ToolCall-15 JSON (100/100, 30/30) |
| `coding-agent-bench-magnitude-eq4_r1..r3.json` | coding-agent-bench v4 runs (871, 750, 837 / 900) |
| `local-agent-evals-{runner,briefing,shuffle}-magnitude-eq4.json` | local-agent-evals raw results |
| `real-tasks-magnitude-eq4.jsonl` | Per-trial own real-task results (18 trials) |
| `ttft-magnitude-glimmer.csv` | TTFT/decode rows 1k–400k (peak_mem_gb blank: no `/status`) |
| `vision-magnitude-eq4.json` | Vision smoke prompts/answers/checks (3 runs/case) |
| `scripts/magnitude_v1_proxy.py` | Local `/v1` → Magnitude `/inference/v1` proxy with default `reasoning_effort` |
| [magnitude.md](../../engines/magnitude.md) | Engine install/API/config notes and gotchas |
