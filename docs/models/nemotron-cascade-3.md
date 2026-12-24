# Nemotron-Labs Cascade-3 30B-A3B

NVIDIA's open MoE model for agentic coding, published on Hugging Face on 2026-12-18 (~31.6B total / ~3B active; hybrid Mamba, MoE and attention layers; 1M context; text only; OpenMDW 1.1).

- Model: <https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B>
- MLX 4-bit (community conversion): <https://huggingface.co/mlx-community/Nemotron-Labs-Cascade-3-30B-A3B-MLX-4bit>

## Quantization and runtime

| Build | Size | Notes |
| --- | ---: | --- |
| mlx-community MLX 4-bit | 17.78 GB | Converted and reloaded with MLX-LM 0.32.2 (`nemotron_h`) |

- Fits the 48 GB Mac on weights alone; KV cache and peak memory are not measured.
- MLX-LM is the runtime the conversion was tested with. Splash and oMLX support, and tool calling on any Mac server, are unverified.
- NVIDIA's card uses `temperature=1.0`, `top_p=0.95`; thinking mode is the template default (`enable_thinking`).

## Published benchmarks (vendor numbers, NVIDIA)

| Benchmark | Cascade-3 | Qwen4-35B-A3B |
| --- | ---: | ---: |
| Terminal-Bench 2.1 | 85.3 | 85.7 |
| Terminal-Bench 4.1 | 18.5 | 21.2 |
| DeepSWE 1.1 | 55.4 | 61.8 |
| FrontierCode-AA 2.0 | 15.7 | 16.1 |
| NL2Repo | 55.6 | 51.7 |
| LiveCodeBench v6 | 84.2 | not reported |

On these numbers it is close to Qwen4 rather than clearly ahead.

## Test plan (T18)

Tested on 2026-12-24 on oMLX and recorded as **not eligible**; testing stopped before TTFT and most real tasks ([results](../benchmarks/results/model-selection.md)). Original plan: Runs every test in the [test matrix](../plans/2026-12-24-model-selection.md#test-matrix) except vision (text-only model), served on oMLX, or MLX-LM if oMLX cannot load it. Tracked in [#19](https://github.com/wakim/local-llm/issues/19).
