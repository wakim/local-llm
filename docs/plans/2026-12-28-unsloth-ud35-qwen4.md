# Experiment: Unsloth Dynamic v3.5 GGUF of Qwen4-35B-A3B (T21)

Task T21 ([#22](https://github.com/wakim/local-llm/issues/22)), opened 2026-12-28.
Status 2026-12-31: **complete** — UD-Q3_K_XL downloaded and served on
llama.cpp b13806 on the M4 Max; report
[gguf-qwen4-ud35.md](../benchmarks/results/gguf-qwen4-ud35.md); raw
[ttft-qwen4-ud35.csv](../benchmarks/results/ttft-qwen4-ud35.csv),
[hard-gates-qwen4-ud35.json](../benchmarks/results/hard-gates-qwen4-ud35.json),
[toolcall15-qwen4-ud35.json](../benchmarks/results/toolcall15-qwen4-ud35.json),
[real-tasks-qwen4-ud35.jsonl](../benchmarks/results/real-tasks-qwen4-ud35.jsonl).
Verdict: 13/13 functional gates, ToolCall-15 100/100, RT-03 pass; ~1.7–2.5x
slower prefill and ~2x slower decode than Splash with 33.4 GB RSS; no basis
to replace the Splash Qwen4 MLX build.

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
| **UD-Q3_K_XL** | **30.9 GB** | **Chosen 2026-12-31**; mentioned in the blog's thinking-length plots |
| UD-IQ4_XS | 32.0 GB | |
| UD-Q4_K_S | 34.2 GB | |
| UD-Q4_K_M | 35.2 GB | |
| UD-Q4_K_XL | 36.6 GB | Tight against the ~36 GB GPU limit on the 48 GB Mac |
| UD-Q5_K_M | 42.4 GB | Closest to the T17 33 GB build in size |

The "16 GB RAM" claim in the post fits the smallest quants, not the 4-bit ones.

## Executed plan

1. [x] User chose **llama.cpp on the Mac + UD-Q3_K_XL** (2026-12-31).
2. [x] llama.cpp **b13806** (build 13806, commit 333ab2e26, 1.2.0-dev) already
   under `~/llm/bin/llama-b13806`; supports `qwen4exp`; no install / sudo.
3. [x] Downloaded 2 shards (19,360,743,520 + 11,520,258,240 B = 30.88 GB) +
   `mmproj-F16.gguf` (899 MB, not loaded) to `~/llm/models/qwen4-ud35/`.
   Served on `127.0.0.1:8000` as alias `qwen4-ud35`:
   `-c 196608 -ctk q8_0 -ctv q8_0 -fa on --jinja --reasoning-effort low --reasoning-format deepseek --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 --repeat-penalty 1.0 --presence-penalty 0.0 --seed 42 -np 1 --metrics`.
   First tried `-c 131072`; needle_128k prompt is 142,540 tokens, so restarted
   at 196,608. Recorded flags, RSS 33.4 GB (no `/status`), 1k chat TTFT
   1.681 s fresh-load / 1.127 s after warm-up, cached 0.079–0.096 s, decode
   72–73 tok/s vs Splash T17 0.681 s / 145–187 tok/s.
4. [x] Hard gates **13/14** (only `stability` fails on llama.cpp `/status`
   404; 13/13 functional incl. needle 8k/32k/128k = 8.4/36.3/206.3 s);
   ToolCall-15 **100/100** (30/30); one OpenCode real task **RT-03 pass**
   (83.9 s, 4/4 hidden tests). Not run: coding-agent-bench, local-agent-evals,
   vision, other real tasks.
5. [x] Wrote `gguf-qwen4-ud35.md`, updated model/engine/comparison/results
   docs and pending tasks; stopped llama-server and tunnel (2026-12-31).

## Done when

One UD3.5 quant served on the Mac through llama.cpp, with hard-gate and
tool-call smoke results, speed and memory recorded, and the server stopped.
**Met 2026-12-31.**
