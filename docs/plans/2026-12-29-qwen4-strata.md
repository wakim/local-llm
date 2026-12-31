# T24 - Test Qwen4-35B-A3B on Strata (queued 2026-12-29, closed partial 2026-12-31)

Status 2026-12-31: **complete as a partial run at the user's request.** T24 ran
Strata 0.2.48 (Control 0.1.100, Qwen4 engine 0.1.100) with the official
**Balanced** package on the M4 Max 48 GB, macOS 27.3.1. TTFT/decode/memory were
measured from 1k to 64k (fresh server restart per size); the 128k run was
cancelled and 400k was extrapolated (~1,900–2,400 s, 32–40 min). Hard gates,
ToolCall-15 and the OpenCode real task were skipped at the user's request.
Verdict: works, but 5.4–8.1x slower cold prefill and ~2x slower decode than
Splash 1.9.1; not a Splash replacement. Report:
[strata-qwen4.md](../benchmarks/results/strata-qwen4.md); raw:
[ttft-strata.csv](../benchmarks/results/ttft-strata.csv); issue
[#26](https://github.com/wakim/local-llm/issues/26).

Issue: https://github.com/wakim/local-llm/issues/26 (T24). Runs after T13 (#14,
retest Muse Glimmer 1.5 on Strata). Outside the model-selection round: T17 (#18)
keeps the Splash 1.9.1 baseline for Qwen4-35B-A3B.

## Why

- Strata 0.2.42+ fixed the macOS Metal blocker (issue #11178 closed, fixed with
  `-mmacosx-version-min=15.0`, AIR v27). Use the latest Strata version available
  at test time; 0.2.48 (Control 0.1.100, released 2026-12-31) was current.
- Qwen4-35B-A3B is our long-context/speed model on Splash (T17); Strata has an
  official `strata-engine/Qwen4-35B-A3B-Strata` package (Balanced 22.6 GB,
  Compact 11.5 GB) and 0.2.45 added pure-GGUF loading on Apple Silicon.
- Compare Strata against the Splash T17 numbers before deciding whether Strata
  is worth a second engine for Qwen4.

## Steps

- [x] Confirm T13 outcome, run `strata update --yes` (0.2.48 / Control 0.1.100;
  Qwen4 engine 0.1.100 downloaded on first launch); stop Splash first, one model
  at a time.
- [x] Decide the build with the user: **official Balanced** (~23 GB .strata +
  11 GB PLE-Q4 + MTP + Vision, ~35 GB; 680 GB free on the Mac).
- [x] Launch with `--no-tui --port 8000 --access local`; MTP drafting on,
  Qwen4 Loop off, 512k context, int8 request (Metal ignores --kv), vision on;
  thinking on / effort high, sampling temp 1.0, top_p 0.95, top_k 20.
- [x] Record flags and GPU memory; measured TTFT/decode 1k–64k with
  `scripts/bench_ttft.py` into `docs/benchmarks/results/ttft-strata.csv` and
  compared with T17 Splash (`ttft-qwen4.csv`). **Partial:** 128k cancelled,
  400k extrapolated (~1,900–2,400 s vs Splash 297.9 s).
- [ ] Hard gates (14) and ToolCall-15; one OpenCode real task through the
  tunnel. **Skipped at user request 2026-12-31.**
- [x] Write `docs/benchmarks/results/strata-qwen4.md`, update
  `docs/models/qwen4-35b-a3b.md`, `docs/engines/strata.md`,
  `docs/engines/comparison.md`, results README and pending tasks; stop server
  and tunnel.

Outcome: Qwen4-35B-A3B Balanced runs on Strata 0.2.48 and prefix-cache hits are
fast (0.06–0.15 s), but cold prefill is 241–328 tok/s (5.4–8.1x slower than
Splash), decode 55–102 tok/s (~2x slower), GPU working set 30.3–36.0 of
37.4 GiB, and at 512k context the engine keeps 0/10240 expert slots resident
(experts from SSD). Not supported as a Splash replacement.
