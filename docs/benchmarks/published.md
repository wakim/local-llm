# Published benchmarks and measurements

All numbers here come from vendors, model authors, or community benchmarks, not from our hardware. Own results go in [results/](results/README.md).

## Coding and agentic benchmarks

Meta table (reasoning `xhigh`; Meta owns Glimmer — vendor numbers):

| Benchmark | What it measures | Muse Glimmer 1.5 | Qwen4-35B-A3B | Inkling 2 Mini |
| --- | --- | ---: | ---: | ---: |
| DeepSWE 1.1 | Repo-level tasks | **74.1** | 63.0 | 48.2 |
| FrontierCode 2.0 | Hard coding | **26.2** | 16.1 | 15.1 |
| Terminal-Bench 4.1 | Terminal work | **34.9** | 21.2 | 5.6 |
| AutomationBench | Task automation | **65.0** | 57.9 | 41.8 |
| Agents' Last Exam 1.1 | Long-horizon agents | **39.7** | 28.9 | 20.7 |
| OSWorld 2.1 | Computer use via screen | **32.1** | 17.2 | 10.0 |
| ScreenSpot Pro | Screen element grounding | 72.6 | 70.0 | **76.5** |
| LiveCodeBench v6 (ISTA) | Competitive coding | **91.1** | 70.9 | 79.6 |
| Tokens per coding task | Efficiency | **66k** | 205k | - |

- ISTA also measured DeepSWE with a smaller advantage for Glimmer: 67.3 vs 62.8. No independent side-by-side benchmark of all three was found.
- Inkling has an MCP Atlas tool-use score of 82.7; the other two are not listed.
- Tool-calling benchmark caveat: a BFCL v4 audit found ~20% evaluation errors; treat BFCL scores cautiously.

## Speed / TTFT measurements

From the Glimmer MLX model card (M4 Max 64 GB, 1 request, greedy):

| Engine | code | prose | agent | JSON | avg | prefill | first token, 10.7k agent prompt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Splash 1.9.0 + DFlash2 | 95 | 57 | 87 | 142 | ~95 | 532 tok/s | 21.5 s |
| oMLX 0.8.7 + DFlash2 block 8 | 67 | 59 | 59 | 79 | 66 | 251 tok/s | 43.3 s |
| No draft | 30 | 30 | 30 | 30 | 30 | - | - |

Community oMLX M4 Max (40-core GPU) generation ranges:

| Context | Qwen4 | Inkling 2 Mini | Muse Glimmer 1.5 |
| --- | --- | --- | --- |
| 4k | 104-133 tok/s | 70-100 tok/s | 30-54 tok/s |
| 32k | 117-118 tok/s | 60-92 tok/s | 38-47 tok/s |
| 128k | 93-100 tok/s | 44-89 tok/s | 26-37 tok/s |

Prefill / TTFT estimates and measurements:

- Splash 1.9.0: 532 tok/s -> 10.7k in 21.5 s; reliable for our M4 Max class.
- oMLX 0.8.7: 251 tok/s -> 43.3 s on 10.7k; another M4 Max 64 GB session reports 243-258 tok/s PP and TTFT 135 s at 32k (with DFlash-2).
- oMLX 0.8.9 Prefill Accelerator V2 (helper machine): Glimmer 59k prompt 416 -> 1,297 tok/s with RTX A6000 24 GB helper; 1,082 tok/s with M5 Max 128 GB helper.
- oMLX A8 prefill `a8_prefill_enabled` (M5 Max): 8K 754 -> 1,159 tok/s; 16K 656 -> 890; 32K 544 -> 740.
- Splash 1.9.1 decode: 48 GB M5 Pro 32-core with ANE 121 tok/s after 300-token prompt, 105 tok/s at 128K (INT4-Q4_K Meta file).
- Splash 1.9.1 int8 prefill PR #1375 (M5 Ultra 64-core): cold TTFT -26-31% for Q4_K at 8K/32K/128K (e.g., 4.30 -> 2.97 s at 8K), -15-18% for other GGUFs/NVFP4; not confirmed on M4.

## Long-context engine comparison (M5 Ultra 96 GB, 512k context)

| Engine | Prompt read | Generation |
| --- | ---: | ---: |
| Splash | 52 s | 368 tok/s |
| Strata 0.2.33 | 1 min 42 s | 220 tok/s |
| oMLX | ~1 min | 117 tok/s |
| llama.cpp | 4 min 26 s | 113 tok/s |

## Long-document TTFT on a 48 GB Mac mini (Glimmer, Splash)

- Short document: 23 s; middle: 1 min 19 s; long: 3 min 0 s (found the needle 3/3). llama.cpp was 56 s / 2 min 59 s / 7 min 2 s. Splash load 16-21 s after first run (first start 79 s).

## Available local eval tools (for our own testing)

| Benchmark | What it measures | Effort | Recommendation |
| --- | --- | --- | --- |
| **Terminal-Bench-Local Core-19** (successor to Mini-20) | Code + terminal, pass/fail tests | ~10 h per model or more | Out of scope this round |
| **HARD-3** | Consistency on 3 repeated tasks | Low | Tie-breaker |
| **ToolCall-15** | Tool calling | Low | Screening |
| Aider Polyglot | Multi-language code edits | Medium (225 exercises) | Optional; 2024 data may be memorized |
| BFCL v4 | Function calling | Medium | Optional; ~20% eval errors audit |
| tau2-bench | Tools in user conversation | High | Skip; needs simulated user model |

Current scoring and tool choices: see [docs/guides/model-validation.md](../guides/model-validation.md) (50% own real tasks, 30% deterministic suites, 20% time per solved task). With 20 tasks, 1-2 points difference is a tie. Keep same agent, context (128k), time limits, recommended temperature, reasoning `high` for everyone; run one model at a time on AC power. **All tests and benchmarks run on the Mac, never on the Windows PC**; the PC is only the SSH control plane.