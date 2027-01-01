# Tasks

Every task with its GitHub issue. Updated 2026-12-31.

The current work is the model-selection round: run every test on every roster model. Which test ran on which model is tracked only in the [test matrix](2026-12-24-model-selection.md#test-matrix).

## Active

In execution order; T14 is independent of the round and was cancelled on 2026-12-24.

| ID | Task | Status | Issue | Notes |
| --- | --- | --- | --- | --- |
| T19 | Compute the composite score and write the decision note | done | [#20](https://github.com/wakim/local-llm/issues/20) | Complete 2026-12-30: Glimmer 81.83, Inkling 76.71, Qwen4 46.63; Glimmer primary on Splash. [ADR 0002](../decisions/0002-opencode-backend-glimmer.md) |
| T23 | Test Muse Glimmer 1.5 30B Thinkingless (token cut at high/xhigh, parity, control) | done | [#25](https://github.com/wakim/local-llm/issues/25) | Outside the model-selection round. Complete 2026-12-30: all 5 arms done; combined reasoning deltas high −26.6%, xhigh −44.9% with quality parity, control +9.0% (no compression); supported in substance (pre-declared ±5 pp band not hit exactly). [Results](../benchmarks/results/glimmer-thinkingless.md), [Plan](2026-12-29-muse-glimmer-thinkingless.md) |
| T25 | Test Magnitude Elastic Quants for Muse Glimmer 1.5 30B (Precise/Balanced) on the M4 Max | done | [#27](https://github.com/wakim/local-llm/issues/27) | Complete 2026-12-30: EQ4 ran all protocol tests; gates 13/14 (stability harness), TC15 100/100, coding 91.0%, LAE runner 100%, real tasks 15/18 pass^3 4/6, vision 15/15, TTFT 2.1–2.6× slower than Splash (400k 4,893.6 s). Verdict: quality parity but not supported as Splash replacement. [Results](../benchmarks/results/magnitude-glimmer-elastic.md), [Plan](2026-12-30-magnitude-elastic-glimmer.md) |
| T27 | Run DeepSeek V4.1 Flash (OpenCode Go) as a cloud baseline | active | [#29](https://github.com/wakim/local-llm/issues/29) | Outside the model-selection round; cloud reference baseline, not a local candidate. Needs user API key. Quality steps only (gates, suites, RT x3, vision if supported); no comparable TTFT/memory. [Plan](2026-12-30-deepseek-v41-flash-opencode.md) |
| T28 | Run MiniCPM-o 5.5 on the Mac with CPM-o Desktop on the Windows PC | cancelled | [#30](https://github.com/wakim/local-llm/issues/30) | Cancelled 2026-12-30 at the user's request. MiniCPM-o 5.5 + CPM-o Desktop (Mac app, ~43 GB cache, Windows app) deployed and uninstalled cleanly; no smoke tests run (task model required by harness architecture). [Plan](2026-12-30-minicpm-o55-cpmo-desktop.md) |
| T29 | Test Agnes 3.1 Flash (GGUF on llama.cpp on the Mac) | active (re-screen pending) | [#31](https://github.com/wakim/local-llm/issues/31) | Outside the model-selection round. Screening 2026-12-31 (llama.cpp b13876, Preyazz IQ4_XS + mmproj-F16): **does not advance** (runner 66.7% < 80%, self-healing starved); gates 12/13 (stability `/status`), TC15 93/100, briefing 12/12, shuffle 6/6, real tasks 2/3, vision 5/5, TTFT cold 1.4/7.2/16.8/39.2 s (1k/5k/10k/30k), decode ~56 tok/s, RSS 27.3 GB. **Follow-up:** runner starvation was the 2,048-token thinking cap; server `--reasoning-budget 1024` + standard runner = 96.7% Unattended Ready (exploratory). Issue reopened: full re-screen under the amended rule (server `--reasoning-budget 1024 --think true`) pending, user runs 2027-01-01. [Report](../benchmarks/results/screening-agnes-31-flash.md), [Thinking-budget note](../benchmarks/results/runner-thinking-budget.md), [Plan](2026-12-31-agnes-31-flash.md), [Model card](../models/agnes-3.1-flash.md) |
| T30 | Test LPTune state-edit adapter on Qwen4-35B-A3B (Metal/CPU port of the llama.cpp integration on the Mac) | active | [#32](https://github.com/wakim/local-llm/issues/32) | Outside the model-selection round. Planned 2026-12-31 (user chose the Metal port over a rented NVIDIA GPU); not started. Fork of the CUDA-only `integrations/llama.cpp` patch (pinned commit 80d05b1) with host-side CPU edit of the 30 F32 Gated DeltaNet states on Metal; adapter `latentport/LPTune-Qwen4-35b-Efficient` (63 MB); paired control vs `--lptune` on 6 real tasks x 3 + screening; pre-declared: supported if generated tokens −25% with passes >= baseline −1/18. [Plan](2026-12-31-lptune-qwen4-metal.md) |
| T14 | Install and use the Skyfall app on the Mac, no benchmarks | cancelled | [#15](https://github.com/wakim/local-llm/issues/15) | Cancelled 2026-12-24; issue closed. The app asks for broad permissions; app, data and permissions removed from the Mac |

## Done

| ID | Task | Issue | Result |
| --- | --- | --- | --- |
| T03 | Vision smoke test for Inkling 2 Mini | [#4](https://github.com/wakim/local-llm/issues/4) | 15/15; [vision-inkling.md](../benchmarks/results/vision-inkling.md) |
| T06 | Mac awake on AC and High Power mode | [#7](https://github.com/wakim/local-llm/issues/7) | Confirmed by the user on 2026-12-23 |
| T11 | Glimmer TTFT, decode and memory at 64k, 128k and 400k | [#12](https://github.com/wakim/local-llm/issues/12) | [Results README](../benchmarks/results/README.md) |
| T13 | Retest Muse Glimmer 1.5 on Strata | [#14](https://github.com/wakim/local-llm/issues/14) | Strata 0.2.48 ran Glimmer GSQ-RCO-IQ3_S on macOS 27.3.1; cold TTFT 50.3 s vs 22.2 s, decode 21.6 vs ~107 tok/s; not supported vs Splash. [strata-glimmer.md](../benchmarks/results/strata-glimmer.md) |
| T26 | Define and run the fast screening battery on every model | [#28](https://github.com/wakim/local-llm/issues/28) | First screening 2026-12-31 on `qwen4-ud35` (UD3.5 UD-Q3_K_XL, llama.cpp b13806 + mmproj): does not advance (gates 12/13 stability `/status`, RT 1/3); TC15 100/100, runner 93.3%, briefing 12/12, shuffle 6/6, vision 5/5. Script fixes merged. [screening-qwen4-ud35.md](../benchmarks/results/screening-qwen4-ud35.md) |
| T21 | Experiment with Unsloth Dynamic v3.5 Qwen4-35B-A3B GGUFs (llama.cpp on the Mac) | [#22](https://github.com/wakim/local-llm/issues/22) | Done 2026-12-31: UD-Q3_K_XL 30.9 GB on llama.cpp b13806; 1k cold TTFT 1.681 s fresh / 1.127 s warm, decode 72-73 tok/s, RSS 33.4 GB; gates 13/14 (no /status), TC15 100/100, RT-03 pass; not enough to replace Splash Qwen4. [gguf-qwen4-ud35.md](../benchmarks/results/gguf-qwen4-ud35.md) |
| T24 | Test Qwen4-35B-A3B on Strata | [#26](https://github.com/wakim/local-llm/issues/26) | Closed partial 2026-12-31 at user request: official Balanced on Strata 0.2.48; 1k–64k cold TTFT 3.7/14.8/33.6/106.8/292.8 s vs Splash 0.68/2.63/5.71/13.18/38.93 s (5.4–8.1x slower), decode 55–102 tok/s, GPU 30–36 GiB; 400k extrapolated ~32–40 min; 128k/400k, gates, TC15 and real task not run. [strata-qwen4.md](../benchmarks/results/strata-qwen4.md) |
| T15 | Glimmer suites and own real tasks | [#16](https://github.com/wakim/local-llm/issues/16) | 15/18 real tasks; [model-selection.md](../benchmarks/results/model-selection.md) |
| T20 | Glimmer vision smoke test | [#21](https://github.com/wakim/local-llm/issues/21) | 15/15; [vision-glimmer.md](../benchmarks/results/vision-glimmer.md) |
| T16 | All remaining tests on Inkling 2 Mini | [#17](https://github.com/wakim/local-llm/issues/17) | 11/18 real tasks; [model-selection.md](../benchmarks/results/model-selection.md) |
| T18 | Nemotron Cascade-3 on oMLX | [#19](https://github.com/wakim/local-llm/issues/19) | Not eligible; stopped by user decision. [model-selection.md](../benchmarks/results/model-selection.md) |
| T17 | Download Qwen4-35B-A3B and run all tests on Splash | [#18](https://github.com/wakim/local-llm/issues/18) | 6/18 real tasks, ToolCall-15 93/100, coding 62.2%, LAE 66.7%, TTFT 1k-400k. [model-selection.md](../benchmarks/results/model-selection.md#qwen4-35b-a3b) |
| T22 | Test Nanbeige4.3-33B on the Mac (oMLX or llama.cpp) | [#24](https://github.com/wakim/local-llm/issues/24) | 12/13 gates (stability harness limit), ToolCall-15 100/100, RT-01 timeout 900 s. [nanbeige4.3-33b.md](../benchmarks/results/nanbeige4.3-33b.md) |

## Replaced

Cancelled on 2026-12-24, then covered when the benchmark work was reopened the same day.

| ID | Task | Issue | Covered by |
| --- | --- | --- | --- |
| T01 | Use the Mac endpoint from a coding agent on the PC | [#2](https://github.com/wakim/local-llm/issues/2) | T15 (done) |
| T02 | Create `real-tasks.md` and record the first run | [#3](https://github.com/wakim/local-llm/issues/3) | T15 (done) |
| T04 | Run the model-validation suite | [#5](https://github.com/wakim/local-llm/issues/5) | T15 (done), T16, T17, T18, T20 |
| T09 | Test Nemotron Cascade-3 | [#10](https://github.com/wakim/local-llm/issues/10) | T18 |
| T12 | Benchmark Qwen4-35B-A3B | [#13](https://github.com/wakim/local-llm/issues/13) | T17 |

## Cancelled

| ID | Task | Issue | Why it stays out |
| --- | --- | --- | --- |
| T05 | Compare Puli and Glimmer answer quality | [#6](https://github.com/wakim/local-llm/issues/6) | Puli is outside the roster: no tool-calling runner on this hardware |
| T07 | Verify and run the skyfall cards SKY-001 to SKY-006 | [#8](https://github.com/wakim/local-llm/issues/8), [#1](https://github.com/wakim/local-llm/issues/1) | Not in this round; needs a Swift 6.4+ toolchain. RT-01..RT-06 are the own real tasks |
| T08 | Evaluate GLM-5.4 Uncensored | [#9](https://github.com/wakim/local-llm/issues/9) | 185 GB, does not fit in 48 GB |
| T10 | Prewarm Splash with the real agent prompt | [#11](https://github.com/wakim/local-llm/issues/11) | Latency optimization, not a model test |

## Done recently

- T26 done 2026-12-31: first real screening with `scripts/run_screening.py` on **qwen4-ud35** (Qwen4-35B-A3B UD3.5 UD-Q3_K_XL on llama.cpp b13806, 131072 ctx + `mmproj-F16.gguf`, `--think true`): gates 12/13 (only `stability` fails, llama.cpp `/status` 404), TC15 100/100, runner 93.3%, briefing 12/12, shuffle 6/6, vision 5/5; real tasks only 1/3 (RT-03 pass; RT-01/RT-05 fail) → **does not advance** under the pre-declared rule. Script fixes: CRLF-safe SSH stdin on Windows, `LLM_MODELS` for ToolCall-15, progress-lines-safe JSON parser, `--think` passed to briefing/shuffle. Report: [screening-qwen4-ud35.md](../benchmarks/results/screening-qwen4-ud35.md); raw: `docs/benchmarks/results/screening-qwen4-ud35-*`; server/tunnel stopped.
- T21 done 2026-12-31: Qwen4-35B-A3B **Unsloth Dynamic v3.5 UD-Q3_K_XL** (2 shards, 30.88 GB) on **llama.cpp b13806** (commit `333ab2e26`), `-c 196608 -ctk q8_0 -ctv q8_0 -fa on --jinja --reasoning-effort low --reasoning-format deepseek` + Qwen4 sampling: 1k chat cold TTFT **1.681 s fresh-load** (1.127 s after warm-up) vs Splash T17 0.681 s, cached 0.079–0.096 s, decode **72–73 tok/s** vs 145–187, RSS **33.4 GB** vs 21.5 GB; hard gates **13/14** (only `stability` fails on `/status` 404; `needle_128k` 142,540-token prompt needed 196k context, passed in 206 s), ToolCall-15 **100/100** (30/30), RT-03 **pass** (1/1, 83.9 s, 4/4 hidden tests). Not run: coding bench, LAE, vision, other real tasks. Verdict: strong quality smoke but ~1.7–2.5x slower prefill and ~2x slower decode; no basis to replace Splash Qwen4. Report: [gguf-qwen4-ud35.md](../benchmarks/results/gguf-qwen4-ud35.md); raw: [ttft-qwen4-ud35.csv](../benchmarks/results/ttft-qwen4-ud35.csv), [hard-gates-qwen4-ud35.json](../benchmarks/results/hard-gates-qwen4-ud35.json), [toolcall15-qwen4-ud35.json](../benchmarks/results/toolcall15-qwen4-ud35.json), [real-tasks-qwen4-ud35.jsonl](../benchmarks/results/real-tasks-qwen4-ud35.jsonl). Server and tunnel stopped.
- T24 done partial 2026-12-31: Qwen4-35B-A3B official **Balanced** on Strata 0.2.48 (Qwen4 engine 0.1.100, 512k context, MTP, loop off, GPU 30.3–36.0 GiB): cold TTFT 1k 3.709 s / 5k 14.837 s / 10k 33.627 s / 30k 106.832 s / 64k 292.833 s vs Splash T17 0.681/2.628/5.705/13.177/38.928 s (~5.4–8.1x slower), decode 55–102 vs 128–190 tok/s, cached 0.061–0.145 s (equal/better). 400k extrapolated ~1,900–2,400 s (32–40 min) vs Splash 297.9 s; first-ever 1k cold run 23.254 s included 19.17 s Metal kernel compile. 128k cancelled, 400k, hard gates, ToolCall-15 and OpenCode real task skipped at user request. Verdict: not supported as Splash replacement. Report: [strata-qwen4.md](../benchmarks/results/strata-qwen4.md); raw: [ttft-strata.csv](../benchmarks/results/ttft-strata.csv).
- T13 done 2026-12-31: Muse Glimmer 1.5 GSQ-RCO-IQ3_S on Strata 0.2.48 (Glimmer engine 0.1.99, DFlash2, 32k context) on macOS 27.3.1: cold TTFT 50.284 s vs Splash 1.9.1 22.194 s (~2.3x slower), cached 0.35–0.37 s vs 0.24 s, decode 21.6 vs 104–108 tok/s (~4.9x slower), device memory 29.2 vs 20.5 GB. Metal blocker gone, but not supported as a Splash replacement. Report: [strata-glimmer.md](../benchmarks/results/strata-glimmer.md); raw: [ttft-strata.csv](../benchmarks/results/ttft-strata.csv).
- T17 done 2026-12-29: Qwen4-35B-A3B on Splash 1.9.1 (32 GB, `--max-memory 36G`, DFlash2): coding-agent-bench mean 62.2% (3 runs), local-agent-evals 66.7% / 11/12 / 6/6, own real tasks 6/18 (pass^3 1/6), TTFT/decode/memory 1k-400k (447,598 tokens, 25.8 GB peak). See [model-selection.md](../benchmarks/results/model-selection.md#qwen4-35b-a3b). T19 is now unblocked.
- T22 done 2026-12-29: Nanbeige4.3-33B on oMLX 0.8.9 (`pyros-vault/Nanbeige4.3-33B-oQ4e`): ToolCall-15 100/100, hard gates 12/13 (stability fails on oMLX `/status` 404), RT-01 timed out at 900 s (2/4 hidden tests), ~21-24 tok/s decode; see [nanbeige4.3-33b.md](../benchmarks/results/nanbeige4.3-33b.md).
- T15 done 2026-12-24: Muse Glimmer 1.5 own real tasks through OpenCode on the PC via SSH tunnel, 6 tasks × 3 trials: **15/18 (83.3%)**, pass^3 5/6 (RT-04 failed 0/3 on non-dict intermediates); see [real-tasks.md](../benchmarks/results/real-tasks.md). Runner now uses `opencode --standalone` so `OPENCODE_CONFIG` is honored.
- Model-selection round started 2026-12-24 (commit `980fd9a`): Glimmer 1.5 ToolCall-15 93/100, local-agent-evals 93.3% runner / briefing 12/12 / shuffle 6/6, coding-agent-bench mean 794.7/900 (3 runs); real-task fixtures and runner under `scripts/`. See [model-selection.md](../benchmarks/results/model-selection.md).
- Inkling 2 Mini vision/screen-grounding smoke test: 15/15 deterministic checks on a synthetic screenshot (OCR, sidebar selection, checkbox state, pixel grounding); see [vision-inkling.md](../benchmarks/results/vision-inkling.md).
- Muse Glimmer 1.5 long-context benchmarks on macOS 27.3.1: re-ran the ~10k baseline and measured 64k, 128k and 400k prompt tokens on Splash 1.9.1; see [results README](../benchmarks/results/README.md).
- Tool-calling smoke tests for Splash 1.9.1 + Muse Glimmer 1.5 and Inkling 2 Mini (`auto`, `required`, tool-result loop, no-tool restraint): see [agent-tool-calls.md](../benchmarks/results/agent-tool-calls.md).
- Puli draft and 21k-context measurements on the M4 Max: see [puli-local.md](../benchmarks/results/puli-local.md).
- README links and sensitive-data check for Phase 0 of the setup plan.
