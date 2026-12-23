# Loyal Puli 30B

Loyal AI's **ternary** 30B text model (released 2026-12-22), built on Meta's Muse Glimmer 1.5 30B with the vision parts removed. Almost every weight is stored as -1, 0 or +1, so the whole download is **~6.9 GB** instead of ~55.7 GB at 16 bits.

- Hugging Face: [LoyalAI/Loyal-Puli-30B](https://huggingface.co/LoyalAI/Loyal-Puli-30B)
- Model page: [loyal.ai/puli](https://loyal.ai/puli)
- License: Loyal's weight modifications under the **No Anthropic License v1.0 (NAL)**; the base Muse Glimmer 1.5 stays Apache 2.0 (plus Meta's usage policy). The NAL forbids Anthropic and anyone acting for it from using Puli, and forbids using Puli or its outputs to train, evaluate or improve Anthropic products (Claude, Claude Code).

## What it is

| Property | Value |
| --- | --- |
| Parameters | 27.85B (30B class) |
| Context | 131K tokens (vendor says it keeps Glimmer's 131K window; our Glimmer notes list 1M native context per Splash docs, so 131K is likely a deployment choice) |
| Weights | Ternary (-1/0/+1) for 312 attention/MLP projections; KV projections 4-bit (18 of them 8-bit), output head 4-bit, embeddings 3-bit, norms BF16 |
| Download size | 6.99 GB (decimal) / ~8x smaller than 16 bits |
| Modalities | Text only (vision tower left out) |
| Features | Thinking with reasoning strength (`low`/`medium`/`high`/`xhigh`), tool calls through the chat template (ATEM format) |
| Status | **First checkpoint**, pass 72 (`sustain_0072` in `pack.json`), still training |

Storage details: each ternary matrix has a learned scale per 128 weights and a gain per 16, stored in a rotated basis (sign flip per input channel + 512-point Hadamard transform). The files use the `glimmer-ternary-v2` format, readable only by the loaders in the repository.

## Runtimes

| Route | Command | Notes |
| --- | --- | --- |
| Mac / MLX | `python Puli/puli_mlx.py "prompt"` | Keeps ternary weights at 2 bits in memory; `--draft` uses DFlash 2 (Z Lab, separate 5.5 GB download, loaded at 4 bits) |
| CUDA packed | `python Puli/chat.py "prompt" --strength low` | Needs PyTorch, safetensors, Triton and a Transformers release with Muse Glimmer 1.5 support |
| vLLM | `python Puli/unpack.py ./Puli-bf16` then `vllm serve ./Puli-bf16 ...` | Unpacking turns the weights back into 16-bit and needs 56 GB extra disk |

There is no GGUF/llama.cpp version yet. `--strength` sets reasoning strength, `--max-tokens` caps the reply, `--file` reads the prompt from a file.

## Published benchmarks

Muse Glimmer 1.5 30B ran at 16 bits on the same tests; "Kept" is Puli's score as a share of it.

| Capability | Benchmark | Glimmer 1.5 | Puli | Kept |
| --- | --- | ---: | ---: | ---: |
| Tool calling (Loyal's own test) | Underdog Bench (120 BFCL tasks) | 67.5 | 78.3 | 116% |
| Many tool calls at once (Loyal's own test) | Underdog Tool Bench (100 BFCL tasks) | 43.0 | 64.0 | 149% |
| Solving user problems | tau2-bench | 87.4 | 80.6 | 92% |
| Completing tasks | tau3-bench (banking included) | 72.2 | 62.0 | 86% |
| Tools and memory | BFCL v4 | 63.9 | 54.4 | 85% |
| Instruction following | IFEval | 92.4 | 84.3 | 91% |
| Instruction following (new rules) | IFBench | 66.0 | 44.7 | 68% |
| Reasoning through long stories | MuSR | 68.6 | 61.8 | 90% |
| Writing code | HumanEval+ | 90.9 | 76.2 | 84% |
| Writing code | MBPP+ | 80.7 | 65.9 | 82% |

- Loyal's card says Puli keeps **85%** on the eight public tests and 94% with their two included. The landing page headline "99%" averages 8 selected tests that include both of Loyal's own benchmarks (where Puli wins) and leaves out IFBench and MBPP+ (where it does worst) - treat it as marketing.
- On BFCL memory subtasks Puli scored 56.1 vs 52.3 for the 16-bit model.
- No maths results were published.
- The baseline is Glimmer at 16 bits; against a 4-bit Glimmer the gap would be smaller in practice.

## Caveats

- It is a derivative of Glimmer 1.5, not a model trained from scratch; the gains on Loyal's own tool benchmarks are not independently verified.
- First checkpoint, still training: quality can shift between releases.
- No GGUF yet; the vLLM route unpacks to 16-bit, so the 6.9 GB advantage only holds with the packed runners.
- Greedy decoding plus a loop-repair heuristic in `chat.py`; at temperature 1.0 the authors report more factual errors in spot checks.
- Speed was measured by the authors on a single M5 Max: 45 tok/s (10 GB peak), 66 tok/s with the DFlash 2 draft, 27 tok/s after a 6k-token prompt.

## Local runs

See [local run notes](../benchmarks/results/puli-local.md) for what we measured on our own hardware.
