# Inkling 2 Mini

Thinking Machines' open-weights model (Apache 2.0, released 2026-11-20 per notes; ~26.4B total / ~3.4B active). A lighter alternative that fits with room to spare, strongest in screen element grounding (ScreenSpot Pro 76.5), weaker in published code/agent benchmarks.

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

## Measured on our M4 Max 48 GB (2026-12-23)

Splash 1.9.1, `lmstudio-community/Inkling-2-Mini-MLX-4bit` (MLX 4-bit affine) with its DFlash2 draft, flags `--reasoning-effort low --persistent-cache --idle-release off --max-memory 28G`, measured from the PC through the SSH tunnel with `scripts/bench_ttft.py`:

| Prompt | Prompt tokens | Cold TTFT | Warm TTFT | Decode tok/s | Peak memory |
| --- | ---: | ---: | ---: | ---: | ---: |
| Agent | 4,840 | 3.8 s | 0.13 s | 152–168 | 18.7 GB |
| Agent | 11,092 | 8.9 s | 0.16 s | 115–145 | 18.3 GB |
| Agent | 25,664 | 18.6 s | 0.42 s | 117 | 19.2 GB |

- The server reported a 586,577-token context with int8 KV cache; weights plus routed experts fit in ~18 GB, well inside the 28 GB cap.
- Prefill is ~1,250-1,380 tok/s, about 2.5-3x faster than Muse Glimmer 1.5 on the same Mac (~400-470 tok/s); decode is equal or better and peak memory is ~2 GB lower.
- Tool calling: structured `tool_calls` work with `tool_choice` `auto` and `required` (see [results/agent-tool-calls.md](../benchmarks/results/agent-tool-calls.md)).
- Vision/screen grounding (2026-12-24): passed 15/15 deterministic checks on a synthetic 1280x720 screenshot (button-label OCR, selected sidebar item, checkbox state, and pixel grounding exact to the target centers within 0–1 px; 0.4–1.8 s per request). See [results/vision-inkling.md](../benchmarks/results/vision-inkling.md). Real screenshots/PDFs remain untested.
- Hard gates (2026-12-24, Splash 1.9.1): passed 14/14 deterministic checks (OpenAI compatibility, tool calls auto/required/restraint/loop, chained and parallel calls, exact JSON/enum/short answer, needle retrieval at ~8.6k/34.1k/136.3k prompt tokens, stability); see [results/hard-gates.md](../benchmarks/results/hard-gates.md).

Role so far: a strong candidate for vision/grounding and tool use, not yet for primary coding until the quality suites, own real tasks and long-context runs are done (T16, [#17](https://github.com/wakim/local-llm/issues/17)).