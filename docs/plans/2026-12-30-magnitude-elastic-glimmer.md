# T25 - Test Magnitude Elastic Quants for Muse Glimmer 1.5 30B on the M4 Max

Issue: https://github.com/wakim/local-llm/issues/27 (T25), opened 2026-12-30.
Outside the model-selection round: T15 (#16) keeps the Splash 1.9.1 + Shiftedx
QAD-INT4 MLX baseline for Muse Glimmer 1.5.

Source: [Tom Greenwald on X](https://x.com/tomgreenwald/status/2137982263241654576)
(2026-12-27): "You can now run Muse Glimmer 1.5 on an 8 GB GPU or 16 GB Mac while
keeping 93% of the original model's coding performance."

Repos:
- Quants and benchmarks: <https://huggingface.co/magnitudedev/Muse-Glimmer-1.5-30B-Magnitude>
- Engine (Apache 2.0): <https://github.com/magnitudedev/magnitude>

**Status 2026-12-30: COMPLETE — not supported as a Splash replacement (partial on
engine viability/quality).** Ran the full model-selection protocol on EQ4:
hard gates 13/14 (`stability` fails only on Splash `/status`), ToolCall-15
100/100, coding-agent-bench v4 91.0% mean, local-agent-evals runner 100% /
briefing 12/12 / shuffle 6/6, real tasks 15/18 pass^3 4/6 (Splash: 15/18
pass^3 5/6), vision 15/15, TTFT 2.1–2.6× slower than Splash (400k 4,893.6 s),
decode 15–20 tok/s at 64–128k and 8–10 at 400k. Real tasks median 184.6 s vs
58.4 s. EQ3/EQ2 were not run. Full results:
[magnitude-glimmer-elastic.md](../benchmarks/results/magnitude-glimmer-elastic.md);
engine notes: [magnitude.md](../engines/magnitude.md); server/proxy/tunnel
stopped.

## Claims to test

From the post (dense 30B, so every weight runs on every token):

| Tier | Bits | Size | Fits | LiveCodeBench v6 vs BF16 | Top-1 match vs BF16 |
| --- | --- | --- | --- | --- | --- |
| Compact | ~2-bit | 7.0 GB | 8 GB GPU / 16 GB Mac | 93% | - |
| Balanced | ~3-bit | 10.5 GB | 12 GB GPU / 24 GB Mac | 98% | 92.2% |
| Precise | ~4-bit | 14.0 GB | 16 GB GPU / 24 GB Mac | 99% | 95.1% |
| (Meta official 4-bit) | 4-bit | ~15.7 GB | - | - | 90.3% |
| (our current QAD-INT4 MLX) | 4-bit | ~18.6 GB | - | - | - |

Two new Magnitude Elastic techniques behind the dense low-bit quants:
1. Continuous mixed precision (EQ1-EQ8): a learned continuous precision curve
   across the 1-bit to 8-bit spectrum; all tiers come from the same stacked weights.
2. On-Policy Distillation (OPD): the quantized model is trained on its own
   generated outputs with BF16 as teacher to avoid reasoning loops at low bit.

Announced next steps for Elastic: fit a model to the exact available memory,
upgrade precision by downloading only missing layers, step layers down as
context grows.

Why it matters here: Muse Glimmer 1.5 is the current local-model leader
(T15/T20) served as ~18.6 GB 4-bit MLX on Splash. On the M4 Max (48 GB,
bandwidth-bound decode for a dense 30B) a 14 GB or 10.5 GB weight set should
free memory for KV cache on long context (we measured up to 400k) and move
fewer bytes per token, potentially cutting TTFT and raising decode tok/s by
roughly 20-25% (Precise) or ~40% (Balanced) if the engine is efficient.

## Feasibility on the M4 Max (48 GB)

- Both tiers fit easily in 48 GB; disk and download are the only cost
  (Precise ~14 GB, Balanced ~10.5 GB). Confirm free disk and the exact repo
  files/revisions before downloading.
- Magnitude supports macOS Apple Silicon, NVIDIA, AMD, Intel and CPU; this
  would be a third engine on the Mac after Splash and oMLX. Verify it exposes
  an OpenAI-compatible server for OpenCode and the benchmark scripts, and that
  the Muse Glimmer quant keeps tool calling, reasoning effort and vision.
- Quants are in Magnitude's own format, not MLX, so Splash cannot serve them.
  Speeds are not directly comparable to T15; compare engines at their own
  numbers and quants at the same engine.

## Proposed plan

1. Check Magnitude on the Mac (version, Apple Silicon backend, CLI/server
   flags, OpenAI-compatible endpoint, tool-call/reasoning/vision support),
   stop Splash first, one model at a time (no sudo; owner runs it if needed).
2. Decide the download with the user (confirm GBs): Precise (~14 GB) first as
   the closest quality match to the T15 baseline; add Balanced (~10.5 GB) if
   the first run is viable.
3. Serve on `127.0.0.1:8000` with the same sampling as T15 (temperature 1.0,
   top-p 0.95, top-k 64) and `low` reasoning effort for daily use. Record
   engine version, flags, quant revision, peak memory.
4. TTFT/decode/memory with `scripts/bench_ttft.py` at 4k/11k/32k/64k, then
   128k and 400k if memory allows; save to
   `docs/benchmarks/results/ttft-magnitude-glimmer.csv` and compare with
   `ttft-splash.csv` (T15/T11).
5. Quality: hard gates (14), ToolCall-15, then if the gates pass
   local-agent-evals and coding-agent-bench, and the 6 OpenCode real tasks
   (RT-01..RT-06 x 3 trials) through the SSH tunnel. Vision smoke test if the
   quant supports vision.
6. Verdict against pre-declared criteria (do not lower thresholds after
   seeing results):
   - Supported if hard gates are 14/14, ToolCall-15 is within noise of 93/100,
     real tasks match the T15 result (>= 15/18, pass^3 >= 5/6), and either
     TTFT/decode improves meaningfully or long-context headroom is larger.
   - Partial if speed or memory improves but a quality set drops, or if the
     engine lacks tool calling/vision/reasoning effort.
   - Not supported otherwise.
7. Write `docs/benchmarks/results/magnitude-glimmer-elastic.md` with raw JSON,
   add the engine notes `docs/engines/magnitude.md`, update
   `docs/models/muse-glimmer-1.5.md`, `comparison.md` and the results README;
   stop the server and tunnel.

## Open risks

- Vendor claims (Top-1 match, LiveCodeBench v6) are not tool-calling or agent
  results; our suites decide.
- Magnitude is new and its Muse Glimmer support may lag on tool calling,
  structured outputs, reasoning-effort control or vision.
- Magnitude quant format and engine are closed to Splash; a win here means a
  second engine/runtime to maintain for the Mac.
- The Elastic "next up" features (exact-memory fit, incremental precision,
  context-stepped precision) may change the quant files after this test.

## Done when

Magnitude + Muse Glimmer 1.5 Elastic (Precise, and Balanced if viable) has
TTFT/decode/memory, hard gates, ToolCall-15 and (if gates pass) real-task
results on the M4 Max, recorded and compared with the Splash T15 baseline, and
the server and tunnel are stopped.
