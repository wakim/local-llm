# Model comparison (December 2026)

Local candidates for a 48 GB Apple Silicon Mac, from the research session on 2026-12-22/23.

## Fit and context

| Model | Open weights / license | Weights (4-bit class) | 400k context? | 1M context? | Notes |
| --- | --- | --- | --- | --- | --- |
| **Muse Glimmer 1.5 30B** | Meta, open weights (Dec 18, 2026) | 17-18.6 GB MLX 4-bit; 21.8 GB Unsloth UD-Q5_K_XL | Yes — measured 399,661 tokens at 23.1 GB peak | Yes, fits (~24 GB with 8-bit KV; ~31 GB with 16-bit) | Dense ~30B; best published code/agent scores; slower prefill/decode than Qwen4 |
| Qwen4-35B-A3B | Apache 2.0 (Dec 3/4, 2026) | Strata Balanced 22.6 GB; ISTA Q3_K 16.6 GB; mlx-community oQ4e-mtp 35 GB | Tight (~31-35 GB total) | Tight (~33 GB Balanced + 8-bit KV) | MoE 35B total / 3B active; fastest generation and prefill |
| Inkling 2 Mini | Thinking Machines, Apache 2.0 (Nov 20, 2026) | ~17 GB 4-bit; Strata SQ-20 19.4 GB | Yes (~31 GB total) | Risky (~34 GB; MTPLX limit ~434k) | Strong screen grounding; weaker published code scores |
| Nemotron Cascade-3 30B-A3B | NVIDIA, OpenMDW 1.1 (Dec 18, 2026) | 17.8 GB MLX 4-bit | Not measured | Not measured | MoE ~31.6B total / ~3B active, text only; tested in T18 and stopped as not eligible ([model card](nemotron-cascade-3.md)) |
| Nanbeige4.3-33B | Nanbeige / BOSS Zhipin, Apache 2.0 (Oct 25, 2026) | BF16 66.2 GB; oQ4e 18.6 GB; GGUF Q4_K_M 20.8 GB | Claimed 512K; practical ~40k on 48 GB | No | Dense 33.1B, text only; tested outside the round in T22: 12/13 gates (stability harness limit), ToolCall-15 100/100, RT-01 timed out, ~21-24 tok/s decode ([model card](nanbeige4.3-33b.md)) |
| Muse Glimmer 1.5 30B Thinkingless | Ash_Eriga edit of Meta weights, Apache 2.0 (Dec 29, 2026) | base GGUF UD-Q4_K_XL 15.7 GB + 452 KiB LoRA; merged Q4_K_M 17.37 GB | As base model | As base model | Training-free rank-1 edit (11 tensors) claimed −33/−35% reasoning tokens at high/xhigh; no MLX build; T23 complete llama.cpp test found −26.6%/−44.9% combined reasoning at high/xhigh with quality parity and control +9.0% (no compression) ([model card](muse-glimmer-thinkingless.md)) |
| Mistral 5 Flash (preview) | Mistral + NVIDIA, open weights | 422B total / 24B active | No | No | Uses ~197 GB in oMLX; server class only |

## Speed expectations on M4 Max 48 GB

Community oMLX measurements (older engine versions, M4 Max with 40-core GPU):

| Context | Qwen4 | Inkling 2 Mini | Muse Glimmer 1.5 |
| --- | --- | --- | --- |
| Generation, 4k | 104-133 tok/s | 70-100 tok/s | 30-54 tok/s |
| Generation, 32k | **117-118 tok/s** | 60-92 tok/s | 38-47 tok/s |
| Generation, 128k | 93-100 tok/s | 44-89 tok/s | 26-37 tok/s |
| Prompt read | ~1,400 tok/s | ~400-1,200 tok/s | ~200-250 tok/s (oMLX 0.8.7); **532 tok/s on Splash 1.9.0** |

Measured on our M4 Max with Splash 1.9.1 ([results](../benchmarks/results/README.md)): Inkling 2 Mini 4-bit prefills at ~1,250-1,380 tok/s (2.5-3x Glimmer's ~400-470 tok/s), decodes 115-168 tok/s and peaks at 18.3-19.3 GB; Glimmer decodes 85-115 tok/s and peaks at 20.5-21.0 GB. For Glimmer at long context (64k-400k tokens), prefill falls from 391 to 169 tok/s, decode from 88 to 49 tok/s, and peak memory reaches 23.1 GB at 400k; warm cache hits stay ~0.5 s.

Glimmer numbers depend heavily on the engine and draft model: Splash 1.9.0 + DFlash2 on M4 Max 64 GB reached ~95 tok/s average generation (67 single-stream tuned), 532 tok/s prefill, 21.5 s TTFT for a 10.7k prompt; oMLX 0.8.7 + DFlash2 was 66 tok/s, 251 tok/s prefill, 43.3 s; without draft ~30 tok/s.

## Published code/agent benchmarks

Meta's table (reasoning `xhigh`; Meta owns Glimmer, so treat as vendor numbers):

| Benchmark | Muse Glimmer 1.5 | Qwen4-35B-A3B | Inkling 2 Mini |
| --- | ---: | ---: | ---: |
| DeepSWE 1.1 | **74.1** | 63.0 | 48.2 |
| FrontierCode 2.0 | **26.2** | 16.1 | 15.1 |
| Terminal-Bench 4.1 | **34.9** | 21.2 | 5.6 |
| AutomationBench | **65.0** | 57.9 | 41.8 |
| Agents' Last Exam 1.1 | **39.7** | 28.9 | 20.7 |
| OSWorld 2.1 | **32.1** | 17.2 | 10.0 |
| ScreenSpot Pro | 72.6 | 70.0 | **76.5** |
| LiveCodeBench v6 (ISTA) | **91.1** | 70.9 | 79.6 |
| Tokens per coding task | **66k** | 205k | - |

The benchmark ranking and caveats are detailed in [published benchmarks](../benchmarks/published.md). The research recommendation shifted to **Glimmer as primary for code quality** and **Qwen4 when speed or long context matters**.

## Other December 2026 releases (not local candidates)

- **GLM-5.4 Uncensored GSQ-RCO IQ1_M** (AtomicChat, Dec 23): 743B text-only MoE abliterated at IQ1_M, 185 GB across 5 GGUF shards, 1M context. Needs llama.cpp GLM Loop support (PR #35707); does not fit 48 GB RAM, only SSD offload. T08 was cancelled ([model card](glm-5.4-uncensored.md)).
- **Mistral 5 Flash / Nano** (Dec 17): Flash 422B/24B active, 1M context, API pricing ~$0.21/$0.60 per 1M tokens; Nano 95B/7B active. Both need server-class memory locally.
- **MedGemma 2** (Google, Dec 2026): medical focus, 26B / ~4B active and E4B variant.
- **Gemini Helium** (Google, Dec 18): closed, efficiency/high-volume focus, not named Flash.
- Older: Gemini 3.8 Flash (Sep 2), GPT-6 Luna (Sep 22, single source), Claude Haiku 5.5 (Oct 7).