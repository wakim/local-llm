# Qwen4-35B-A3B

Alibaba's open-weights MoE model (Apache 2.0), released around 2026-12-03/04. 35B total parameters, ~3B active per token, accepts text, image, and video. Best local choice for **speed** and **long context**, and the recommended model for contexts above ~64k.

## Quantizations

| Build | Size | Notes |
| --- | ---: | --- |
| Strata Balanced | 22.6 GB | Selects same token as original in 96.8% of cases per Strata; needs an extra table read from SSD (11.5 GB) |
| ISTA Q3_K | 16.6 GB | 99.8% of original score with 6 GB less; extra table 21.8 or 41 GB on SSD |
| mlx-community oQ4e-mtp | 35 GB | Used in some M4 Max 48 GB oMLX measurements (tight fit) |
| Strata Compact | 11.5 GB | 1M-context memory saver but loses quality |

Strata's own packages use `.strata` files tied to the Strata engine; switching to Splash or llama.cpp requires another download.

## Performance and memory

- M4 Max 48 GB, oMLX (measurement reported on macOS 27.2.1): **135-143 tok/s at 1k context**, 64 tok/s at 32k.
- Community M4 Max oMLX: 104-133 tok/s at 4k, 117-118 at 32k, 93-100 at 128k; prefill ~1,400 tok/s (reads a 10k prompt in ~7 s).
- Memory estimates: weights 23-27 GB + KV cache at 400k 8.4 GB (16-bit) / 4.2 GB (8-bit) -> ~31-35 GB total; practical 400-500k, more with 8-bit cache.
- 1M context: Strata Balanced 22.6 GB + 10.7 GB (8-bit KV) -> ~33 GB total, tight and only with 8-bit cache. ISTA Q3_K 16.6 GB -> ~26 GB with 8-bit cache.
- Author warning: Qwen4 with 512k cached generation ran at ~190-117 tok/s on M5 Ultra 96 GB across engines (Splash 368, Strata 220, oMLX 117, llama.cpp 113 tok/s).

## Configuration gotchas

- **Do not run Qwen4 in oMLX on macOS 15**: open bug jundot/omlx#6367 crashes the whole Mac (reported on an M4 Max). Community measurement was on macOS 27.2.1. Our Mac has macOS 26.4+, outside macOS 15.
- On oMLX, enable **SSD N-gram Offload** for Qwen4: without it the process reaches 34-36 GB, near the ~36 GB GPU limit; with it a similar-size version stayed at ~27 GB.
- Strata settings: drafting (MTP/DFlash) on; Qwen4 loop add-on off (about 1/3 slower with no clear quality gain); reasoning with temperature 1.0, top-p 0.95, top-k 20.
- Sampling (from research): temperature 1.0, top-p 0.95, top-k 20 during reasoning.

## Benchmarks

See [published benchmarks](../benchmarks/published.md). Qwen4 trails Glimmer on published code/agent scores (DeepSWE 63.0 vs 74.1, Terminal-Bench 21.2 vs 34.9) but generates faster and uses more tokens per task (205k vs 66k).

## Test plan (T17)

Not installed yet. Runs every test in the [test matrix](../plans/2026-12-24-model-selection.md#test-matrix) with `mlx-community/Qwen4-35B-A3B-4bit` (~33 GB) on Splash 1.9.1. That build exceeds the 28G cap used for the other models, so the memory configuration comes first. Tracked in [#18](https://github.com/wakim/local-llm/issues/18).
