# Experiment: Unsloth Dynamic v3.5 GGUF of Qwen4-35B-A3B

Task T21 ([#22](https://github.com/wakim/local-llm/issues/22)), opened 2026-12-28.

Source: [Unsloth AI on X](https://x.com/UnslothAI/status/2137572385423606208):
"Today, we're releasing the strongest Qwen4 GGUFs! Introducing Unsloth
Dynamic v3.5 ... Run on 16GB RAM."
Repo: <https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF>.
Blog: <https://unsloth.ai/docs/basics/dynamic-3.0-ggufs/unsloth-dynamic-3.5-ggufs>.

The UD3.5 quants target agentic use (Terminal Bench 4.1, DeepSWE v1.1) with
thinking length closer to FP8 than other providers. The release includes a
1M-context chat template (Qwen4 `preserve_thinking=True` by default) and
vision support through `mmproj-F16.gguf` (0.9 GB).

This is an experiment **outside the model-selection round**. T17 (#18) keeps
`mlx-community/Qwen4-35B-A3B-4bit` on Splash. Only if the user decides the
GGUF replaces that build does the matrix change.

## Quant choices (from the HF repo, 2026-12-28)

Each quant ships as two shards; the second shard is 11.52 GB for the 3-4 bit
builds.

| Quant | Total download | Notes |
| --- | ---: | --- |
| UD-IQ2_XS | 24.5 GB | Smallest listed; blog says 2-bit quants think up to 1.5x longer |
| UD-Q2_K_XL | 27.7 GB | |
| UD-IQ3_S | 29.9 GB | |
| UD-Q3_K_XL | 30.9 GB | Mentioned in the blog's thinking-length plots |
| UD-IQ4_XS | 32.0 GB | |
| UD-Q4_K_S | 34.2 GB | |
| UD-Q4_K_M | 35.2 GB | |
| UD-Q4_K_XL | 36.6 GB | Tight against the ~36 GB GPU limit on the 48 GB Mac |
| UD-Q5_K_M | 42.4 GB | Closest to the T17 33 GB build in size |

The "16 GB RAM" claim in the post fits the smallest quants, not the 4-bit ones.

## Proposed plan

1. Decide with the user: engine (llama.cpp `llama-server` with Metal on the
   Mac, or Unsloth Desktop) and quant to download; confirm the GBs before the
   download.
2. Check whether `llama-server` is installed on the Mac or install it with
   Homebrew (no sudo). Record the version and the flags used.
3. Download one quant on the Mac, serve an OpenAI-compatible endpoint on port
   8000, and record: flags, peak memory, TTFT, decode tok/s at a short prompt.
4. Minimal experiment: hard gates (14), ToolCall-15, and one OpenCode real
   task via the tunnel if the gates pass. Watch for tool-call parsing with the
   Qwen4 chat template and `preserve_thinking`.
5. Write the results to `docs/benchmarks/results/gguf-qwen4-ud35.md`, compare
   with the existing Qwen4 and Glimmer numbers, and stop the server and
   tunnel at the end of every session.

## Done when

One UD3.5 quant served on the Mac through llama.cpp, with hard-gate and
tool-call smoke results, speed and memory recorded, and the server stopped.
