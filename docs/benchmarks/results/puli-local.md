# Loyal Puli 30B on the M4 Max

Measured on 2026-12-23 on the MacBook Pro 16" (M4 Max, 48 GB, macOS 26.7.2) with the packed MLX runner from the model repository. Weights stay at 2 bits in memory; no vLLM unpack and no GGUF involved.

## Setup

- Model: `LoyalAI/Loyal-Puli-30B`, revision `4050012f91e3fb088446b4938b4fbb3553564bc0`, 6.5 GiB on disk (text only).
- Runtime: Python 3.12 (uv venv at `~/models/puli/.venv`), `mlx 0.33.0`, `mlx-lm 0.32.2`, `huggingface_hub 2.8.0`, no draft model.
- Command: `.venv/bin/python Loyal-Puli-30B/puli_mlx.py "<prompt>" --strength <low|high> --max-tokens N`
- Stats are printed by the script; wall time includes model load.

## Results

| # | Prompt | Strength | Prompt tokens | Output tokens | First token | Decode | Peak memory | Wall time |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | "Answer in one sentence. Why does ice float?" | low | 66 | 93 | 1.6 s | 40 tok/s | 9.5 GB | 10.3 s |
| 2 | "Explain in a few paragraphs how ternary quantization works..." | low | 69 | 575 | 0.7 s | 47 tok/s | 9.5 GB | 19.2 s |
| 3 | 4.1k-token file prompt (inference notes + question) | low | 4,138 | 169 | 16.4 s | 45 tok/s | 10.5 GB | 26.5 s |
| 4 | "List three differences between prefill and decode..." | high | 69 | 372 | 0.7 s | 47 tok/s | 9.5 GB | 15.0 s |
| 5 | "Why does a Python dict lookup run in O(1)?" | low | 76 | 116 | 0.7 s | 47 tok/s | 9.5 GB | - |
| 6 | same question | high | 76 | 200 | 0.7 s | 47 tok/s | 9.5 GB | - (no answer: hit the limit while thinking) |
| 7 | same question | high | 76 | 293 | 0.7 s | 47 tok/s | 9.5 GB | 19.4 s |

Runs 5 and 6 were made in one SSH call that took 26.7 s in total (two model loads); the wall time per run is therefore not listed.

## Observations

- Matches the author's ballpark: they measured 45 tok/s and 10 GB peak on an M5 Max; we got 40-47 tok/s and 9.5-10.5 GB peak. Run 1 is slower because it includes model load.
- Decode is flat at 45-47 tok/s once loaded, including at 4.1k context. Prefill on run 3 was ~250 tok/s (16.4 s for 4,138 tokens) - much slower than Splash's 532 tok/s prefill for Glimmer 1.5 on the same Mac, which is expected from a Python MLX loop versus Splash's optimized prefill.
- Quality spot checks only: answers were correct and well formed on these prompts (the ice-floats answer was right). No tool-calling test here - the MLX runner has no tools flag; that needs `chat.py` or the vLLM route with the ATEM chat template.
- The Windows PC was not tried: the RTX 4050 Laptop has 6 GB VRAM, less than the ~7 GB packed weights plus KV cache, and the packed CUDA runner needs Triton and a Transformers release with Muse Glimmer 1.5 support.

## Splash

Splash cannot serve Puli. The weights use the packed ternary format `glimmer-ternary-v2`, which only the repository loaders (`puli_mlx.py`, `chat.py`) read; the only way to feed a conventional MLX engine would be `unpack.py` to 16 bits (~56 GB), which does not fit in the Mac's 48 GB. There is no engine-side speedup to chase here. The available optimizations are the DFlash 2 draft, shorter prompts, a lower `--strength` and a smaller `--max-tokens`.

`--strength high` thinks first and the thinking counts toward `--max-tokens`: with 200 it produced no answer, with 700 it answered after 293 output tokens. Use 600+ for `high`. Its answer was more precise (it named collision resolution) than `low`'s, which was correct but simpler.

## Next steps

- Try `--draft` (DFlash 2, separate 5.5 GB download, pending user confirmation) on short and 6k+ prompts to reproduce the card's crossover (66 tok/s short, slower after 6k tokens).
- Validate tool calls through the vLLM unpack route (`unpack.py` + `vllm serve`).
- Run the same prompts through Glimmer 1.5 on Splash for a side-by-side quality comparison.
