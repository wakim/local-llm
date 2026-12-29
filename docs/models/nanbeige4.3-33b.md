# Nanbeige4.3-33B

Open-weight dense reasoning and agent model from Nanbeige LLM Lab (the foundation-model team at BOSS Zhipin / Kanzhun). Released on Hugging Face on 2026-10-25 under Apache 2.0 (the repo lists no LICENSE file).

- Model: <https://huggingface.co/Nanbeige/Nanbeige4.3-33B>
- Base: <https://huggingface.co/Nanbeige/Nanbeige4.3-33B-Base>
- FP8 build (official): <https://huggingface.co/Nanbeige/Nanbeige4.3-33B-FP8>
- GGUF (bartowski): <https://huggingface.co/bartowski/Nanbeige_Nanbeige4.3-33B-GGUF>
- MLX 4-bit (oMLX oQ4e): <https://huggingface.co/pyros-vault/Nanbeige4.3-33B-oQ4e>

## Architecture

| Property | Value |
| --- | --- |
| Parameters | 33.1B dense (33,118,977,024) |
| Architecture | `LlamaForCausalLM`: 52 layers, hidden 7,168, SwiGLU 22,016, GQA 56 Q / 8 KV heads of 128, vocab 166,912, untied embeddings |
| Context | 524,288 tokens (claimed) |
| Modality | Text only |
| Thinking | On by default; model card recommends temperature 0.6 / top-p 0.95 (agentic work often 1.0) |
| Tool calling | XML recommended, JSON supported; Transformers, SGLang, vLLM (BF16 recipes use TP=4) |

## Quantization and runtime

| Build | Size | Notes |
| --- | ---: | --- |
| BF16 | 66.2 GB | Needs ~4 GPUs or a 96 GB Mac |
| Official FP8 | ~35.5 GB | vLLM/SGLang |
| bartowski GGUF Q4_K_M | 20.79 GB | llama.cpp; ~213 KB KV per token (7 GB at 32k) |
| bartowski GGUF Q5_K_M / Q6_K / Q8_0 | 25.07 / 29.02 / 35.20 GB | Fit 48 GB at short context |
| pyros-vault oQ4e (oMLX) | 19.46 GB (18.12 GiB) | oMLX oQ 4-bit |
| Community MLX 4-bit | ~18.6 GB | mlx-lm / oMLX |

- **Splash cannot serve it** (incoai/splash#595: attention shape, norm epsilon, no matching DFlash2 draft; installer refuses it). Engine from the T22 plan is oMLX or llama.cpp.
- Dense 33B, so generation is slower than MoE models of similar size: an oMLX benchmark on M5 Max (40c, 128 GB) reported 13.6 tok/s at 64k context with 30.9 GB peak; no measurement on our M4 Max 48 GB yet. A community note says 4-bit on an RTX 4090 reaches ~42 tok/s with valid tool calls and 64k context.
- Tool calling with the Nanbeige chat template on a Mac OpenAI-compatible server is unverified.

## Published benchmarks (vendor numbers, highest thinking effort)

Compared with Qwen3.8-27B, Muse-Glimmer-30B and Gemma4-31B; Nanbeige reports leading 17 of the 20 rows.

| Benchmark | Nanbeige4.3-33B | Qwen3.8-27B | Muse-Glimmer-30B |
| --- | ---: | ---: | ---: |
| Terminal-Bench 2.1 | **80.9** | 73.0 | 61.8 |
| Terminal-Bench 4.0 | **23.8** | 6.3 | 1.6 |
| DeepSWE | **65.5** | 42.5 | 4.4 |
| SWE-Bench Pro | 60.3 | **61.7** | 51.2 |
| NL2Repo | **53.0** | 48.3 | 27.4 |
| SkillsBench | **61.1** | 56.4 | 39.7 |
| Automation Bench | **54.2** | 38.3 | 15.2 |
| Claw-Eval (pass^3) | **78.3** | 75.2 | 57.3 |
| Toolathlon-Verified | **70.4** | 68.5 | 47.2 |
| DeepPlanning | **63.3** | 49.2 | 21.4 |
| Tau3-Bench | **48.8** | 48.5 | 33.7 |
| GPQA Diamond | 89.5 | 89.2 | 83.5 |
| AIME 2026 | **95.2** | 94.5 | 94.7 |
| AA-LCR | **84.0** | 82.0 | 83.3 |

The vendor table scores Muse-Glimmer-30B far below what we measured on our own tests, so these numbers are context only.

Artificial Analysis (independent): Intelligence Index v5 **20**, level with Qwen3.8-27B (xhigh); strong terminal use, weak knowledge (AA-Omniscience accuracy 11.67%, HLE-Diamond 6.9%, Terminal-Bench 4.1 29.3, FrontierCode-AA 2.0 10.7).

## Test results (T22, 2026-12-29)

Tested on oMLX 0.8.9 with `pyros-vault/Nanbeige4.3-33B-oQ4e` (18.6 GB loaded). Tracked in [#24](https://github.com/wakim/local-llm/issues/24); plan [2026-12-29-nanbeige43-33b.md](../plans/2026-12-29-nanbeige43-33b.md); full results [nanbeige4.3-33b.md](../benchmarks/results/nanbeige4.3-33b.md).

- Hard gates 12/13 (only `stability` failed: oMLX has no Splash `/status`; needles 8k/32k passed, 128k not run because the dense KV cache does not fit).
- ToolCall-15 **100/100** (30/30), temperature 0.
- Real task RT-01 (1 trial, 900 s): timed out, 2/4 hidden tests passed.
- Speed: short chat ~24 tok/s decode, TTFT 4.61 s cold / 1.12 s warm; agent ~10k tokens 52.1 s cold / 0.65 s warm; peak 36.5 GB at ~38k tokens (hard memory pressure).
- Conclusion: strong tool calling but too slow for the harness as a dense 33B; not a replacement for Glimmer or Qwen4.
- Comparison: ToolCall-15 100 vs 93 for Glimmer, Inkling and Qwen4 and 70 for Cascade-3; decode 21-24 tok/s vs 104-145 tok/s for Glimmer and Inkling on Splash. The official composite score is not computed yet (T19); Nanbeige is outside the round and has no composite score. See the [comparison table](../benchmarks/results/nanbeige4.3-33b.md#comparison-with-the-roster).
