# Local measurement results

This folder stores our own measurements on the M4 Max 48 GB MacBook. What is still missing per model: [test matrix](../../plans/2026-12-24-model-selection.md#test-matrix).

Measured on 2026-12-23 (macOS 26.7.2, Splash 1.9.1, Muse Glimmer 1.5 MLX 4-bit QAD, DFlash2 draft, flags `--reasoning-effort low --persistent-cache --idle-release off --max-memory 28G`, measured from the Windows PC through the SSH tunnel with `scripts/bench_ttft.py`):

| Prompt | Prompt tokens | Cold TTFT | Prefill tok/s | Warm TTFT | Decode tok/s | Peak memory |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Short chat | 1,133 | 2.5 s | ~445 | 0.19–0.24 s | 65–72 | 20.5 GB |
| Agent | 4,749 | 11.8 s | ~402 | 0.23 s | 85–115 | 21.0 GB |
| Agent | 10,389 | 22.2 s | 468 | 0.24 s | 107–115 | 20.5 GB |
| Agent | 29,259 | 66.7 s | ~439 | 0.24 s | 91–99 | 20.9 GB |

After a restart with the persistent cache kept, the 10.4k agent prompt produced its first token in 0.29–0.44 s instead of 22.2 s. Warm runs are complete prefix-cache hits, so they skip prefill almost entirely.

## Long context (2026-12-24, macOS 27.3.1)

Same engine, model, flags and method, with a fresh server and clean cache dir per prompt size (cold-1 is genuinely uncached; cold-2 and cold-3 are in-run prefix-cache hits). Re-ran the ~10k baseline first because the Mac moved from macOS 26.7.2 to 27.3.1: cold TTFT stayed at 22.2 s. The 400k run used `scripts/bench_ttft.py --timeout 5400` because its prefill alone takes ~39 min.

| Prompt | Prompt tokens | Cold TTFT | Prefill tok/s | Warm TTFT | Decode tok/s | Peak memory |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Agent (~10k re-baseline) | 10,389 | 22.2 s | 468 | 0.24–0.26 s | 104–108 | 20.5 GB |
| Agent | 63,973 | 163.5 s | 391 | 0.23–0.24 s | 79–88 | 20.9 GB |
| Agent | 127,857 | 464.1 s | 276 | 0.39–0.50 s | 68–74 | 21.3 GB |
| Agent | 399,661 | 2,364.8 s (~39.4 min) | 169 | 0.49–0.50 s | 45–51 | 23.1 GB |

Prefill speed falls steadily with context (468 -> 391 -> 276 -> 169 tok/s), and decode drops from ~107 to ~49 tok/s at 400k, while peak memory stays well inside the 28G cap (int8 KV; 23.1 GB at 400k). Prefix-cache hits remain ~0.5 s even at 400k, so the cost is concentrated in the first uncached prompt read.

`--target-tokens` is an approximation (the real counts come from the response `usage`); the target values used were 13150, 90200, 182100 and 573000 for the four rows above. Reproduce with:

~~~bash
# On the Mac: fresh server and clean cache dir per size, one model at a time
splash serve --model Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX \
  --reasoning-effort low --persistent-cache --idle-release off --max-memory 28G \
  --cache-dir ~/.cache/splash-bench-<size>

# On the Windows PC over the SSH tunnel (ssh -N -L 8000:127.0.0.1:8000 macbook)
python scripts/bench_ttft.py --kind agent --target-tokens <N> --runs 3 --label cold \
  --timeout 5400 --csv docs/benchmarks/results/ttft-splash.csv --notes "~<size> prompt tokens; macOS 27.3.1; fresh server, clean cache dir"
~~~

oMLX 0.8.9 comparison (same prompt, `a8_prefill_enabled` on, DFlash2 block 8; `ttft-omlx.csv`): 51.5 s cold TTFT (10,466 tokens, ~203 tok/s prefill), 0.33–0.54 s warm, 58–85 tok/s decode. Splash is 2.3x faster at cold prefill and ~1.4x at decode on this Mac.

## Inkling 2 Mini

Measured on 2026-12-23 with the same Mac, flags and method (Splash 1.9.1, MLX 4-bit affine, Inkling's DFlash2 draft; `ttft-inkling.csv`):

| Prompt | Prompt tokens | Cold TTFT | Warm TTFT | Decode tok/s | Peak memory |
| --- | ---: | ---: | ---: | ---: | ---: |
| Agent | 4,840 | 3.8 s | 0.13 s | 152–168 | 18.7 GB |
| Agent | 11,092 | 8.9 s | 0.16 s | 115–145 | 18.3 GB |
| Agent | 25,664 | 18.6 s | 0.42 s | 117 | 19.2 GB |

The same 13,150-token target renders as 11,092 tokens with Inkling's tokenizer and 10,389 with Glimmer's, so compare prefill speed rather than seconds: ~1,250 tok/s vs ~470 tok/s, a ~2.5-3x gain. Decode is equal or better and peak memory is ~2 GB lower. The 25,664-token cold run reported 573 tok/s decode; that is an outlier of the short 256-token sample (the warm run gave 117 tok/s).

### 1k to 400k (2026-12-24, macOS 27.3.1)

Fresh server and clean cache dir per size; same prompt targets as Glimmer (`ttft-inkling.csv`):

| Prompt tokens | Cold TTFT | Warm TTFT | Decode tok/s | Peak memory |
| ---: | ---: | ---: | ---: | ---: |
| 1,102 (chat) | 0.9 s | 0.09 s | 106–133 | 18.1 GB |
| 70,538 | 75.1 s | 0.18–0.28 s | 117–148 | 19.4 GB |
| 141,400 | 262.2 s | 0.26–0.29 s | 83–100 | 20.5 GB |
| 442,916 | 1,288.6 s | 0.32–0.34 s | 67–78 | 25.2 GB |

Tool-calling notes live in `agent-tool-calls.md`. Vision/screen-grounding smoke test: see [vision-inkling.md](vision-inkling.md) (15/15 deterministic checks passed on a synthetic screenshot); Muse Glimmer 1.5 also passed 15/15, see [vision-glimmer.md](vision-glimmer.md).

## Vision and screen grounding — Inkling 2 Mini (2026-12-24)

Splash 1.9.1 + Inkling 2 Mini, synthetic 1280x720 screenshot, 3 runs per case via `scripts/vision_smoke.py` (temperature 0, max_tokens 512). All 15 checks passed: button-label OCR (0.49 s avg), selected sidebar item (0.44 s), checkbox state (0.41 s), and pixel grounding within 0–1 px of the target centers for the Delete account button (1.33 s) and Settings sidebar item (1.77 s). Full notes and limits: [vision-inkling.md](vision-inkling.md).

## Hard gates — Muse Glimmer 1.5 and Inkling 2 Mini (2026-12-24)

`scripts/hard_gates.py` ran the 14 deterministic hard gates from the validation guide (temperature 0, fresh server and clean cache per model, Splash 1.9.1, flags `--reasoning-effort low --persistent-cache --idle-release off --max-memory 28G`, one run per gate). Both models passed **14/14**: OpenAI compatibility, tool calls auto/required, restraint, tool-result loop, chained and parallel calls, exact JSON/enum/short answer, needle retrieval at ~8k/32k/128k, and stability.

- Needle prompt tokens (Glimmer / Inkling): 7,920 / 8,595 (8k, 17.0 s / 8.1 s), 31,029 / 34,131 (32k, 72.7 s / 31.6 s), 123,479 / 136,290 (128k, 396.7 s / 188.5 s); exact checksum returned in all six runs.
- Peak memory: 21.8 GB (Glimmer) and 21.23 GB (Inkling), memory pressure normal, no truncation/crash.
- Summary, method and limits: [hard-gates.md](hard-gates.md). Raw traces: [hard-gates-glimmer.json](hard-gates-glimmer.json), [hard-gates-inkling.json](hard-gates-inkling.json).
- Not covered by this Splash-only summary: Loyal Puli 30B (no tool calling in its MLX runner; Splash cannot serve it on 48 GB), Nemotron Cascade-3 (oMLX, T18, stopped), Nanbeige4.3-33B (oMLX, T22, outside the round). Qwen4-35B-A3B gates and vision are in the [model-selection results](model-selection.md) (T17, partial).

## Model selection for OpenCode (2026-12-24)

Started the full validation protocol to pick the best local model as an OpenCode backend on the PC through the SSH tunnel. Roster: Muse Glimmer 1.5 30B, Inkling 2 Mini, Qwen4-35B-A3B and Nemotron-Labs Cascade-3 30B-A3B (last two approved for download). Summary, method and progress: [model-selection.md](model-selection.md); plan: [2026-12-24-model-selection.md](../../plans/2026-12-24-model-selection.md).

Glimmer 1.5 results (Mac, 2026-12-24): ToolCall-15 **93/100** (28/30; only TC-03 failed), local-agent-evals runner **93.3%** (self-healing 0/10 -> 8/10), briefing 12/12 pass^3, shuffle 6/6 strict, coding-agent-bench **mean 794.7/900 (88.3%)** across 3 runs (812, 755, 817; POSIX regex is the weak spot), own real tasks via OpenCode on the PC **15/18 (83.3%)**, pass^3 5/6 (RT-04 0/3; median 58.4 s and 163,567 input tokens per trial). See [real-tasks.md](real-tasks.md) for the method, per-task and per-trial tables. Raw files: `toolcall15-glimmer.json`, `local-agent-evals-*-glimmer.json`, `coding-agent-bench-glimmer*.json`, `real-tasks-glimmer.jsonl`.

## Nanbeige4.3-33B — T22 experiment, outside the selection round (2026-12-29)

oMLX 0.8.9 with `pyros-vault/Nanbeige4.3-33B-oQ4e` (oQ4e, 18.6 GB loaded) on the M4 Max 48 GB, server defaults (temperature 1.0, top_p 0.95, max_tokens 32,768), `OMLX_BASE_PATH=~/llm/omlx-t22`, headless. Splash cannot serve this model (incoai/splash#595). Full report: [nanbeige4.3-33b.md](nanbeige4.3-33b.md); model card: [nanbeige4.3-33b.md](../../models/nanbeige4.3-33b.md).

| Prompt | Prompt tokens | Cold TTFT | Warm TTFT | Decode tok/s | Peak memory |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short chat | 942 | 4.61 s | 1.12 s | 24.2 | not measured |
| Agent | 8,733 | 52.1 s | 0.65 s | 21.6 | not measured |

Raw: [ttft-nanbeige.csv](ttft-nanbeige.csv). Observed peak 36.5 GB at a ~38k-token prompt during RT-01 (oMLX hard memory pressure); memory above ~40k context is not practical on 48 GB. Hard gates 12/13 (`stability` fails on oMLX `/status` 404; needle 8k/32k passed, 128k not run), ToolCall-15 **100/100**, RT-01 failed (timeout 900 s, 2/4 hidden tests). Raw: [hard-gates-nanbeige.json](hard-gates-nanbeige.json), [toolcall15-nanbeige.json](toolcall15-nanbeige.json), [real-tasks-nanbeige.jsonl](real-tasks-nanbeige.jsonl).
## Qwen4-35B-A3B (T17, 2026-12-24 / resumed 2026-12-29)

Splash 1.9.1, `mlx-community/Qwen4-35B-A3B-4bit`, `incoai/Qwen4-35B-A3B-DFlash2` draft, flags `--reasoning-effort low --persistent-cache --idle-release off --max-memory 36G`, fresh server and clean cache dir per size, 3 runs per size (`cold-1` uncached; `cold-2/3` in-run prefix-cache hits). Raw: [ttft-qwen4.csv](ttft-qwen4.csv). Full results: [model-selection.md](model-selection.md#qwen4-35b-a3b).

| Prompt | Prompt tokens | Cold TTFT | Warm TTFT | Decode tok/s | Peak memory |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short chat ~1k | 1,121 | 0.68 s | 0.10 s | 145-187 | 21.5 GB |
| Agent ~5k | 4,722 | 2.63 s | 0.08-0.09 s | 143-173 | 21.5 GB |
| Agent ~10k | 11,046 | 5.71 s | 0.07-0.08 s | 128-177 | 21.5 GB |
| Agent ~30k | 25,774 | 13.18 s | 0.07-0.09 s | 148-171 | 21.5 GB |
| Agent ~64k | 71,140 | 38.93 s | 0.10-0.31 s | 166-190 | 21.8-21.9 GB |
| Agent ~128k | 142,782 | 85.43 s | 0.14-0.15 s | 153-164 | 22.6 GB |
| Agent ~400k | 447,598 | 297.91 s | 0.22-0.25 s | 135-157 | 25.7-25.8 GB |

All sizes fit inside the 36G cap. Other Qwen4 results (2026-12-24 and 2026-12-29): hard gates 14/14, vision 15/15, ToolCall-15 93/100, coding-agent-bench mean 62.2% (3 runs), local-agent-evals 66.7% / 11/12 / 6/6, own real tasks 6/18 (pass^3 1/6). Raw: `hard-gates-qwen4.json`, `vision-qwen4.json`, `toolcall15-qwen4.json`, `coding-agent-bench-qwen4_r1..3.json`, `local-agent-evals-*-qwen4.json`, `real-tasks-qwen4.jsonl`.


## Muse Glimmer 1.5 30B Thinkingless - T23 experiment (2026-12-29/30)

llama.cpp b13806 on the Mac, base `unsloth/Muse-Glimmer-1.5-30B-GGUF` `UD-Q4_K_XL` (15.69 GB) with 452 KiB `thinkingless_lora.gguf` or `thinkingless_control.gguf` via `--lora`, sampling temp 0.6 / top_p 0.95 / seed 42, max_tokens 65536. All 5 arms complete (lora/xhigh coding bench and control/xhigh finished 2026-12-30); server stopped. Combined paired reasoning-token deltas: high **-26.6%** (gates -29.9%, TC15 -25.4%, coding v2 -26.2%) and xhigh **-44.9%** (gates -51.0%, TC15 -17.2%, coding v2 -48.9%) with quality parity (gates 13/14 all arms - only the Splash `/status` stability check; ToolCall-15 93→100 high and 100→100 xhigh; coding v2 481→481 high, 481→483 xhigh). Control/xhigh: -16.4% gates, -9.8% TC15, +15.9% coding v2, **+9.0% combined** (no compression) with 483/500 coding. Verdict: supported in substance; the pre-declared ±5 pp band was not hit exactly (high 1.4 pp smaller, xhigh 4.9 pp larger cut than claimed). Full report: [glimmer-thinkingless.md](glimmer-thinkingless.md); model card: [muse-glimmer-thinkingless.md](../../models/muse-glimmer-thinkingless.md); raw files: `glimmer-thinkingless-summary.json`, `hard-gates-thinkingless-*.json`, `toolcall15-thinkingless-*.json`, `coding-agent-bench-thinkingless-*.json`, `requests-thinkingless-*.jsonl`.

## Magnitude Elastic EQ4 for Muse Glimmer 1.5 30B - T25 experiment (2026-12-30)

Magnitude 0.3.59 on the Mac, `magnitudedev/Muse-Glimmer-1.5-30B-Magnitude` **EQ4 (Precise)** (13.95 GB + 1.66 GB projector + 1.88 GB DFlash2 drafter), 1M context, sampling temp 1.0 / top_p 0.95 / top_k 64, reasoning_effort low injected by `scripts/magnitude_v1_proxy.py`. Same full tests as the round: hard gates **13/14** (`stability` fails only on Splash `/status`), ToolCall-15 **100/100**, coding-agent-bench v4 **91.0% mean** (871/750/837 of 900), local-agent-evals runner **100%** / briefing 12/12 / shuffle 6/6, real tasks **15/18 (83.3%), pass^3 4/6** (median 184.6 s), vision **15/15**, TTFT 10k **54.4 s** / 64k 416.8 s / 128k 990.4 s / 400k **4,893.6 s** with decode ~15–20 tok/s at 64–128k and 8–10 tok/s at 400k. Verdict: not supported as a Splash replacement (quality parity/edge, 2–3× slower, pass^3 4/6 vs 5/6). Full report: [magnitude-glimmer-elastic.md](magnitude-glimmer-elastic.md); engine: [magnitude.md](../../engines/magnitude.md); raw files: `hard-gates-magnitude-eq4.json`, `toolcall15-magnitude-eq4.json`, `coding-agent-bench-magnitude-eq4_r1..3.json`, `local-agent-evals-*-magnitude-eq4.json`, `real-tasks-magnitude-eq4.jsonl`, `ttft-magnitude-glimmer.csv`, `vision-magnitude-eq4.json`.

## Strata 0.2.48 for Muse Glimmer 1.5 30B - T13 experiment (2026-12-31)

Strata 0.2.48 (Control 0.1.100, Glimmer engine 0.1.99) on the Mac, official Glimmer **GSQ-RCO IQ3_S** GGUF (13 GB) + DFlash2 Q4_K drafter (1.5 GB) + Q8_0 projector (1.9 GB), 32k context, fp16 KV, parallel 1, drafting auto, sampling temp 1.0 / top_p 0.95 / top_k 64. At the ~10.7k agent prompt (`agent-13150`, 10,338 tokens): cold TTFT **50.284 s** (206 tok/s prefill), cached 0.35–0.37 s, decode **21.6 tok/s**, device memory **29.2 GiB** (engine log; no `/status`). Splash 1.9.1 baseline: 22.194 s (468 tok/s), 0.24 s, 104–108 tok/s, 20.5–20.6 GB. Verdict: the Metal blocker is fixed and Strata serves Glimmer on macOS 27.3.1, but it is ~2.3x slower at cold prefill and ~4.9x slower at decode with ~9 GB more memory; **not supported as a Splash replacement**. Full report: [strata-glimmer.md](strata-glimmer.md); engine notes: [strata.md](../../engines/strata.md); raw: [ttft-strata.csv](ttft-strata.csv).

## Strata 0.2.48 for Qwen4-35B-A3B Balanced - T24 experiment, partial (2026-12-31)

Strata 0.2.48 (Control 0.1.100, Qwen4 engine 0.1.100) on the Mac, official **Balanced** package (23 GB `.strata` + 11 GB PLE-Q4 + MTP + Vision, ~35 GB), 512k context, fresh server restart per size, sampling temp 1.0 / top_p 0.95 / top_k 20 (thinking), MTP drafting, loop off. Measured 1k–64k: cold TTFT **3.709 s** (1k, 1121 tok) / 14.837 s (5k) / **33.627 s** (10k) / 106.832 s (30k) / **292.833 s** (64k) vs Splash T17 0.681 / 2.628 / 5.705 / 13.177 / 38.928 s (**5.4–8.1× slower**); decode **55–102 tok/s** vs 128–190; cached TTFT 0.06–0.15 s (equal-or-better); GPU working set 30.3–36.0 of 37.4 GiB vs Splash 21.5–21.8 GB. First-ever cold run at 1k took 23.254 s including a one-time 19.17 s Metal prompt-kernel compile. Engine warned 0/10240 expert slots resident at 512k context (experts from SSD). **400k extrapolated to ~1,900–2,400 s (32–40 min) vs Splash 297.9 s** (128k run cancelled, 400k not run); hard gates, ToolCall-15 and real task skipped at user request. Verdict: works, but **not supported as a Splash replacement for Qwen4**. Full report: [strata-qwen4.md](strata-qwen4.md); raw: [ttft-strata.csv](ttft-strata.csv) (Qwen4 rows).

## Qwen4-35B-A3B Unsloth Dynamic v3.5 UD-Q3_K_XL on llama.cpp - T21 experiment (2026-12-31)

llama.cpp **b13806** (commit 333ab2e26) on the Mac, **unsloth/Qwen4-35B-A3B-GGUF** **UD-Q3_K_XL** (2 shards, **30.9 GB**; mmproj-F16 downloaded but not loaded), `-c 196608 -ctk q8_0 -ctv q8_0 --jinja --reasoning-effort low --reasoning-format deepseek --temp 1.0 --top-p 0.95 --top-k 20 -np 1`. 1k chat TTFT **1.681 s fresh-load** (667 tok/s; 1.127 s after warm-up) vs Splash T17 0.681 s, cached 0.079–0.096 s (equal), decode **72–73 tok/s** vs 145–187, RSS **33.4 GB** vs 21.5 GB. Hard gates **13/14** (only `stability` fails on llama.cpp `/status` 404; first pass at 131k context missed `needle_128k` because the prompt is 142,540 tokens; at 196k context it passed in 206 s), **ToolCall-15 100/100** (30/30, vs Splash Qwen4 93/100), **RT-03 pass** (1/1, 83.9 s, 4/4 hidden tests). Verdict: UD3.5 works on llama.cpp with strong quality smoke, but is ~1.7–2.5× slower at prefill and ~2× at decode with ~12 GB more RSS; no basis to replace the Splash Qwen4 build. Full report: [gguf-qwen4-ud35.md](gguf-qwen4-ud35.md); raw: [ttft-qwen4-ud35.csv](ttft-qwen4-ud35.csv), [hard-gates-qwen4-ud35.json](hard-gates-qwen4-ud35.json), [toolcall15-qwen4-ud35.json](toolcall15-qwen4-ud35.json), [real-tasks-qwen4-ud35.jsonl](real-tasks-qwen4-ud35.jsonl).

## Screening battery — qwen4-ud35 (T26, 2026-12-31)

First real screening report with `scripts/run_screening.py`: **Qwen4-35B-A3B UD3.5 UD-Q3_K_XL on llama.cpp b13806**, 131072 context, `-mm mmproj-F16.gguf`, `--think true` for local-agent-evals. **Verdict: does not advance** under the pre-declared rule — hard gates **12/13** (`stability` fails on `/status` 404; 8k/32k screen has 13 gates), real tasks **1/3** (RT-03 pass; RT-01/RT-05 fail). Passing: ToolCall-15 **100/100**, runner **93.3%**, briefing **12/12**, shuffle **6/6** (0 hijacks), vision **5/5**; TTFT cold 1.1 s (1k) / 4.5 s (5k) / 10.7 s (10k) / 25.3 s (30k), decode ~70–73 tok/s. Report: [screening-qwen4-ud35.md](screening-qwen4-ud35.md); raw: `screening-qwen4-ud35-*.json|csv|jsonl`.

## Screening battery — agnes-31-flash (T29, 2026-12-31)

**Agnes 3.1 Flash, Preyazz IQ4_XS + mmproj-F16 on llama.cpp b13876**, 131072 context, `--reasoning-effort low --presence-penalty 1.0`, `--think true` for local-agent-evals. **Verdict: does not advance** under the pre-declared T26 rule — **local-agent-evals runner 66.7% (<80)** (tool calling 36/36, math 5/5, self-healing 0/10 starved at 2,048 eval tokens with thinking on). Passing: hard gates **12/13** (`stability` fails on `/status`; 8k/32k screen has 13 gates), ToolCall-15 **93/100** (TC-12), briefing **12/12**, shuffle **6/6** (0 hijacks), real tasks **2/3** (RT-01/RT-03 pass, RT-05 fail), vision **5/5**; TTFT cold 1.4 s (1k) / 7.2 s (5k) / 16.8 s (10k) / 39.2 s (30k), decode ~55–57 tok/s, RSS ~27.3 GB; MTP-2 slower (61.8 vs 62.2 tok/s, 32% acceptance). Report: [screening-agnes-31-flash.md](screening-agnes-31-flash.md); raw: `screening-agnes-31-flash-*.json|csv|jsonl`.

## Runner self-healing starvation — thinking budget (2026-12-31)

Exploratory follow-up after T29 and T17: the `local-agent-evals` runner hardcodes `max_tokens=2048` for the self-healing turns; with thinking on, models spend all 2,048 tokens reasoning and return no code (starved). **Agnes** (llama.cpp `--reasoning-budget 1024`, standard runner, `--think true`): **96.7% Unattended Ready** (9/10 -> 9/10) vs 66.7% baseline starved. `--reasoning off` + `--think false`: 66.7% (9/10 -> 0/10, no starvation). Harness budget 8,192 in the self-heal only (3 trials): 9/10 -> 9, 10, 9 /10 (~97.8% composite). **Qwen4 Splash**: T17 66.7% reproduced with `--reasoning-effort low` + `--think false` (thinking not actually disabled; also `--think true` starves); `--reasoning-effort none` + `--think false` = **100%** (8 -> 10); `--reasoning-effort low --thinking-token-budget 1024` + `--think true` = **100%** (10 -> 10). Recommended rule amendment: declare a server-side thinking budget (llama.cpp `--reasoning-budget N`, Splash `--thinking-token-budget N`) or disable thinking for real; Qwen4 T17 runner corrected to 100% (composite ~49.95, ranking unchanged); Agnes T29 verdict stands until a full re-screen under the amended flags. Report: [runner-thinking-budget.md](runner-thinking-budget.md); raw: `explore-*.json`.

## Result files

| File | What it records |
| --- | --- |
| `ttft-splash.csv` | Cold/warm TTFT, prompt tokens, prefill tok/s, decode tok/s, context size, engine flags, date |
| `ttft-inkling.csv` | Same for Inkling 2 Mini on Splash |
| `ttft-omlx.csv` | Same for oMLX (with/without `a8_prefill_enabled`, DFlash on/off) |
| `agent-tool-calls.md` | Tool-calling validation notes per engine |
| `vision-inkling.md` | Vision/screen-grounding smoke test summary for Inkling 2 Mini |
| `vision-inkling.json` | Raw per-run vision traces (content, reasoning, usage, checks) |
| `vision-glimmer.md`, `vision-glimmer.json` | Vision smoke test summary and raw traces for Muse Glimmer 1.5 |
| `hard-gates.md` | Deterministic hard-gates summary for Muse Glimmer 1.5 and Inkling 2 Mini |
| `hard-gates-glimmer.json` | Raw per-gate results for Muse Glimmer 1.5 |
| `hard-gates-inkling.json` | Raw per-gate results for Inkling 2 Mini |
| `model-selection.md` | Model-selection summary for OpenCode use, 2026-12-24 |
| `toolcall15-glimmer.json` | ToolCall-15 raw results for Muse Glimmer 1.5 |
| `local-agent-evals-*-glimmer.json` | local-agent-evals raw results (runner, briefing, shuffle) for Muse Glimmer 1.5 |
| `coding-agent-bench-glimmer_r1..3.json` | coding-agent-bench v4 raw results (3 runs) for Muse Glimmer 1.5 |
| `real-tasks.md` | Own real coding tasks summary (method, pass/fail, time and tokens) |
| `real-tasks-glimmer.jsonl` | Raw per-trial results of the 6 own real tasks for Muse Glimmer 1.5 |
| `ttft-nanbeige.csv` | TTFT/decode for Nanbeige4.3-33B on oMLX (T22) |
| `hard-gates-nanbeige.json` | Hard gates raw results for Nanbeige4.3-33B (T22, oMLX; 13 gates, 12/13) |
| `toolcall15-nanbeige.json` | ToolCall-15 raw results for Nanbeige4.3-33B (100/100) |
| `real-tasks-nanbeige.jsonl` | Raw per-trial real task results for Nanbeige4.3-33B (RT-01 trial 1, timeout) |
| `nanbeige4.3-33b.md` | Nanbeige4.3-33B T22 report and cross-model comparison |
| `ttft-qwen4.csv` | TTFT/decode/memory for Qwen4-35B-A3B on Splash, 1k to 400k (T17) |
| `coding-agent-bench-qwen4_r1..3.json` | coding-agent-bench v4 raw results (3 runs) for Qwen4-35B-A3B |
| `local-agent-evals-*-qwen4.json` | local-agent-evals raw results (runner, briefing, shuffle) for Qwen4-35B-A3B |
| `real-tasks-qwen4.jsonl` | Raw per-trial results of the 6 own real tasks for Qwen4-35B-A3B |
| `magnitude-glimmer-elastic.md` | Magnitude Elastic EQ4 (T25) full report, raw files and verdict |
| `ttft-magnitude-glimmer.csv` | TTFT/decode for Magnitude EQ4, 1k to 400k (T25) |
| `strata-glimmer.md` | Strata 0.2.48 vs Splash for Muse Glimmer 1.5 (T13) report and verdict |
| `ttft-strata.csv` | TTFT/decode for Strata 0.2.48: Glimmer ~10.7k (T13) and Qwen4 1k–64k Balanced (T24) |
| `strata-qwen4.md` | Strata 0.2.48 vs Splash for Qwen4-35B-A3B Balanced (T24 partial + 400k extrapolation) |
| `gguf-qwen4-ud35.md` | Qwen4-35B-A3B Unsloth UD3.5 UD-Q3_K_XL on llama.cpp (T21 report) |
| `ttft-qwen4-ud35.csv` | 1k chat TTFT/decode for UD-Q3_K_XL on llama.cpp (T21) |
| `hard-gates-qwen4-ud35.json`, `toolcall15-qwen4-ud35.json`, `real-tasks-qwen4-ud35.jsonl` | T21 raw hard gates, ToolCall-15 and RT-03 results |
| `screening-qwen4-ud35.md`, `screening-qwen4-ud35-*` | T26 first screening report and raw artifacts (hard gates, ToolCall-15, LAE, TTFT, RT, vision, state) |
| `screening-agnes-31-flash.md`, `screening-agnes-31-flash-*` | T29 screening report and raw artifacts for Agnes 3.1 Flash (llama.cpp b13876, Preyazz IQ4_XS) |
| `runner-thinking-budget.md`, `explore-*.json` | 2026-12-31 exploratory runner self-healing/thinking-budget investigation (Agnes llama.cpp, Qwen4 Splash) |

## Measurement checklist

- Record exact macOS version, engine version, model repo + revision, quantization, draft model, context length, KV cache format.
- Note whether the prompt is the first cold request, a cached second turn, or after a server restart.
- Keep Mac on AC power, High Power mode, no other heavy apps.
- For each run log: prompt tokens, time to first token, generation tokens/s, peak memory (`ps`/engine dashboard).