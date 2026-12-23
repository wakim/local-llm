# Inkling 2 Mini

Thinking Machines' open-weights model (Apache 2.0, released 2025-11-20 per notes; ~26.4B total / ~3.4B active). A lighter alternative that fits with room to spare, strongest in screen element grounding (ScreenSpot Pro 76.5), weaker in published code/agent benchmarks.

## Quantizations

| Build | Size | Notes |
| --- | ---: | --- |
| Strata SQ-20 | 19.4 GB | Official result identical to original in their tests |
| Strata SQ-10 | 10.5 GB | Optional small model for the Windows PC (GPU+RAM split) for summaries/classification |
| lmstudio-community MLX 4-bit | ~17 GB | Fits with plenty of headroom on 48 GB |
| MTPLX-optimized | ~? | MTPLX claims faster than oMLX (85 vs 58 tok/s), author's own test |

## Performance and memory

- Generation on M4 Max class: 70-100 tok/s at 4k, 60-92 at 32k, 44-89 at 128k.
- Prefill ~400-1,200 tok/s (32k read in ~30 s to 5 min depending on engine).
- Memory: ~17 GB weights; 400k KV cache 13.4 GB (16-bit) / 6.7 GB (8-bit) -> ~31 GB total; 1M cache 34 / 17 GB -> risky. MTPLX limits 48 GB Macs to ~434k context.
- Strata default reasoning is `low`; raise to `medium` or `high` for code. Sampling: temperature 1.0, top-p 1.0, top-k off.

## Benchmarks

Published comparisons are in [published benchmarks](../benchmarks/published.md). It wins ScreenSpot Pro (76.5 vs 72.6 Glimmer / 70.0 Qwen4) and has an MCP Atlas tool-use score of 82.7, but trails badly in Terminal-Bench 4.1 (5.6 vs 34.9) and DeepSWE 1.1 (48.2 vs 74.1).