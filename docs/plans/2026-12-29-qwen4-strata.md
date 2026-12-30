# T24 - Test Qwen4-35B-A3B on Strata (queued 2026-12-29)

Issue: https://github.com/wakim/local-llm/issues/26 (T24). Runs after T13 (#14, retest Muse Glimmer 1.5 on Strata). Outside the model-selection round: T17 (#18) keeps the Splash 1.9.1 baseline for Qwen4-35B-A3B.

## Why

- Strata 0.2.45 (engine 0.1.97) fixed the macOS Metal blocker (issue #11178 closed, fixed in 0.2.42 with `-mmacosx-version-min=15.0`, AIR v27; the 0.1.97 Glimmer metallib was checked and targets `air64_v27-apple-macosx15.0.0`).
- Qwen4-35B-A3B is our long-context/speed model on Splash (T17); Strata has an official `strata-engine/Qwen4-35B-A3B-Strata` package (Balanced 22.6 GB, Compact 11.5 GB) and 0.2.45 added pure-GGUF loading on Apple Silicon.
- Compare Strata against the Splash T17 numbers before deciding whether Strata is worth a second engine for Qwen4.

## Steps

- [ ] Confirm T13 outcome and current Strata version on the Mac (`strata update`, app/control 0.2.45+, engine 0.1.97+); stop Splash first, one model at a time.
- [ ] Decide the build with the user before downloading GBs: official Balanced package (22.6 GB + 11.5 GB extra table on SSD) or a pure GGUF; check free disk and 48 GB unified memory headroom.
- [ ] Launch with `--no-tui --port 8000 --access local`; drafting (MTP/DFlash) on, Qwen4 loop add-on off; sampling temperature 1.0, top_p 0.95, top_k 20 (reasoning).
- [ ] Record flags, peak memory, TTFT/decode at 1k-400k with `scripts/bench_ttft.py` into `docs/benchmarks/results/ttft-strata.csv`; compare with T17 Splash (`ttft-qwen4.csv`).
- [ ] Hard gates (14) and ToolCall-15; one OpenCode real task through the tunnel if the gates pass.
- [ ] Write `docs/benchmarks/results/strata-qwen4.md`, update `docs/models/qwen4-35b-a3b.md` and `docs/engines/strata.md`; stop server and tunnel.

Done when Qwen4-35B-A3B is served on Strata on the Mac with gates, ToolCall-15 and TTFT/decode/memory results recorded and compared with Splash T17.
