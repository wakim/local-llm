# T24 - Test Qwen4-35B-A3B on Strata (queued 2026-12-29)

Status 2026-12-31: T13 is done (Glimmer GSQ-RCO-IQ3_S ran on Strata 0.2.48 but was ~2.3x slower at prefill and ~4.9x slower at decode than Splash; [strata-glimmer.md](../benchmarks/results/strata-glimmer.md)). T24 is unblocked; Strata 0.2.48 / Control 0.1.100 is installed on the Mac. Reconsider scope with the user given the T13 result.

Issue: https://github.com/wakim/local-llm/issues/26 (T24). Runs after T13 (#14, retest Muse Glimmer 1.5 on Strata). Outside the model-selection round: T17 (#18) keeps the Splash 1.9.1 baseline for Qwen4-35B-A3B.

## Why

- Strata 0.2.42+ fixed the macOS Metal blocker (issue #11178 closed, fixed with `-mmacosx-version-min=15.0`, AIR v27). Use the latest Strata version available at test time; 0.2.48 (Control 0.1.100, released 2026-12-31) is current, and 0.2.45 (engine 0.1.97) had its Glimmer metallib verified as `air64_v27-apple-macosx15.0.0`.
- Qwen4-35B-A3B is our long-context/speed model on Splash (T17); Strata has an official `strata-engine/Qwen4-35B-A3B-Strata` package (Balanced 22.6 GB, Compact 11.5 GB) and 0.2.45 added pure-GGUF loading on Apple Silicon.
- Compare Strata against the Splash T17 numbers before deciding whether Strata is worth a second engine for Qwen4.

## Steps

- [ ] Confirm T13 outcome, then run `strata update` and use the latest Strata version at test time (must be >= 0.2.42 / engine >= 0.1.94 with AIR v27; 0.2.47 / 0.1.99 is the latest on 2026-12-30); stop Splash first, one model at a time.
- [ ] Decide the build with the user before downloading GBs: official Balanced package (22.6 GB + 11.5 GB extra table on SSD) or a pure GGUF; check free disk and 48 GB unified memory headroom.
- [ ] Launch with `--no-tui --port 8000 --access local`; drafting (MTP/DFlash) on, Qwen4 loop add-on off; sampling temperature 1.0, top_p 0.95, top_k 20 (reasoning).
- [ ] Record flags, peak memory, TTFT/decode at 1k-400k with `scripts/bench_ttft.py` into `docs/benchmarks/results/ttft-strata.csv`; compare with T17 Splash (`ttft-qwen4.csv`).
- [ ] Hard gates (14) and ToolCall-15; one OpenCode real task through the tunnel if the gates pass.
- [ ] Write `docs/benchmarks/results/strata-qwen4.md`, update `docs/models/qwen4-35b-a3b.md` and `docs/engines/strata.md`; stop server and tunnel.

Done when Qwen4-35B-A3B is served on Strata on the Mac with gates, ToolCall-15 and TTFT/decode/memory results recorded and compared with Splash T17.
