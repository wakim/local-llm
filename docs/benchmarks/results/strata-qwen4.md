# Strata 0.2.48 for Qwen4-35B-A3B Balanced on the M4 Max (T24, partial)

Tested on 2026-12-31 on the M4 Max 48 GB Mac (macOS 27.3.1) as an experiment
outside the model-selection round. Issue: [#26](https://github.com/wakim/local-llm/issues/26).
Plan: [2026-12-29-qwen4-strata.md](../../plans/2026-12-29-qwen4-strata.md).
Model card: [qwen4-35b-a3b.md](../../models/qwen4-35b-a3b.md).
Engine notes: [strata.md](../../engines/strata.md).

**Status: PARTIAL — closed 2026-12-31 at the user's request.** Measured TTFT,
decode and memory from 1k to 64k prompt tokens; the 128k run was cancelled and
400k was not run (extrapolated below). Hard gates, ToolCall-15 and the OpenCode
real task were not run. The official Balanced build works on Strata 0.2.48,
but it is **much slower than Splash 1.9.1**: 5.4–8.1x slower cold prefill,
~2x slower decode, and more GPU memory. **Not supported as a Splash
replacement.** Strata server and SSH tunnel were stopped at the end.

## Setup

- Engine: **Strata 0.2.48** (Control **0.1.100**; Qwen4 shape engine
  **0.1.100** `q4_lite` `macos-arm64-metal`, downloaded during the task).
  `strata update --yes` reported Control, main engine 0.1.98 and Glimmer
  engine 0.1.99 already current.
- Weights: official `strata-engine/Qwen4-35B-A3B-Strata` **Balanced**:
  `Qwen4-35B-A3B-Balanced.strata` (23 GB) + `Qwen4-35B-A3B-PLE-Q4.gguf`
  (11 GB) + `Qwen4-35B-A3B-MTP.strata` (358 MB) + `Qwen4-35B-A3B-Vision.strata`
  (852 MB), ~35 GB total under
  `~/.local/share/strata/Strata-data/models/qwen4-35b-a3b/`. First launch also
  prepared the Metal pack once (`metal/balanced/`). Served model ID:
  `qwen4-35b-a3b-balanced`.
- Launch flags:
  `strata launch --model balanced --family qwen4-35b-a3b --context 512k --kv int8 --vision on --parallel 1 --drafting auto --loop off --tune skip --no-tui --yes --port 8000 --access local`.
  Effective engine args: `--pack ... --native Balanced.gguf --native-dense-gguf Balanced.gguf --ple-gguf Qwen4-35B-A3B-PLE-Q4.gguf --expert-profile profile.bin --expert-cache 64 --mmap-experts --prefill auto --spec 2 --vision --max-context 524288 --prompt-cache-spread`.
  Drafting resolved to **MTP** (DFlash2 is for Qwen3.8-Flash-Next only); Loop
  off; 1 slot; 512k context (to cover a 400k test); vision on.
- Memory / Metal: on macOS the Metal window stores the K/V in int8 and ignores
  `--kv` (the engine log prints `kv=fp16/524288/vram`). Log warnings at load:
  `experts_ssd_gib=16.88`, `only 0 of 10240 expert slots resident (< 1000);
  decode will be heavily PCIe/CPU bound (consider lowering --max-context)`.
  GPU working set in `strata status` ranged **30.3–36.0 of 37.4 GiB** across
  the measured sizes; Strata has no `/status`, so `peak_mem_gb` in the CSV
  holds that GPU figure.
- Sampling / reasoning: server default for thinking mode is **temperature 1.0,
  top_p 0.95, top_k 20**; launch config had `thinking: on`, `effort: high`.
  `bench_ttft.py` sends temp 1.0 / top_p 0.95 and no `reasoning_effort`.
- First-run compile: the very first cold prompt (1k) took **23.254 s**,
  including a one-time **19.169 s** Metal prompt-kernel compile
  (`strata metal: prompt kernels ... ready in 19169 ms`). A fresh server
  restart gave **3.709 s**; the CSV keeps the restarted runs and notes the
  compile separately.
- Protocol: same deterministic prompts, `scripts/bench_ttft.py --runs 3` and
  fresh server restart (conversation spill cleared) per size as T17;
  `cold-1` is the uncached prompt, `cold-2/3` are in-memory prefix-cache hits.

## Measured results vs Splash 1.9.1 T17

Raw: [ttft-strata.csv](ttft-strata.csv) (Qwen4 rows). Splash baseline:
[ttft-qwen4.csv](ttft-qwen4.csv). Prompt token counts match T17 exactly.

| Size | Prompt tokens | Strata cold TTFT | Splash cold TTFT | Ratio | Strata prefill | Splash prefill | Strata decode | Splash decode | Strata GPU mem | Splash mem |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1k chat | 1,121 | 3.709 s | 0.681 s | 5.45x | 302 tok/s | 1,646 tok/s | 98.2–101 tok/s | 145–187 tok/s | 30.3 GiB | 21.5 GB |
| 5k agent | 4,722 | 14.837 s | 2.628 s | 5.65x | 318 tok/s | 1,797 tok/s | 89.7–98.3 tok/s | 143–173 tok/s | 36.0 GiB | 21.5 GB |
| 10k agent | 11,046 | 33.627 s | 5.705 s | 5.89x | 328 tok/s | 1,936 tok/s | 89.8–102.2 tok/s | 128–177 tok/s | 34.9 GiB | 21.5 GB |
| 30k agent | 25,774 | 106.832 s | 13.177 s | 8.11x | 241 tok/s | 1,956 tok/s | 55.0–64.3 tok/s | 148–171 tok/s | 30.3 GiB | 21.5 GB |
| 64k agent | 71,140 | 292.833 s | 38.928 s | 7.52x | 243 tok/s | 1,827 tok/s | 84.8–92.4 tok/s | 166–190 tok/s | 34.9 GiB | 21.8 GB |

- Cached TTFT (`cold-2/3`): Strata **0.061–0.145 s** vs Splash
  **0.073–0.312 s** — prefix-cache hits are equal or slightly faster.
- Cold prefill is the bottleneck: 5.4–8.1x slower, mostly flat around
  240–330 tok/s vs Splash 1.8–2.0k tok/s. Decode is ~1.5–2.8x slower.
- The 30k run had the lowest decode (55–64 tok/s); single 256-token samples
  are noisy.

## 400k extrapolation (not measured)

The 128k run was cancelled and 400k was not run at the user's request. Two
independent estimates for the 447,598-token prompt:

- Linear time-per-token fit over the measured 10k–64k cold runs
  (slope 0.004313 s/token): 33.6 + (447,598 − 11,046) x 0.004313 = **~1,917 s
  (~32 min)**.
- Scale the Splash 400k result (297.909 s) by the observed 64k slowdown
  (292.833 / 38.928 = 7.52x): **~2,241 s (~37 min)**.

**Extrapolated 400k cold TTFT: ~1,900–2,400 s (32–40 min)**, vs Splash
**297.9 s (~5.0 min)** (~6.4–8.0x slower). 128k similarly extrapolates to
~500–640 s vs Splash 85.4 s. Decode at 400k extrapolates to **~60–70 tok/s**
(64k measured 85–92; Splash falls from ~180 at 64k to ~135 at 400k); cached
TTFT at 400k likely ~0.2–0.5 s. Memory should stay near the 37.4 GiB working
set cap (already 30.3–36.0 GiB at 64k; the 512k K/V window is preallocated).
These are estimates, not measurements. A shorter context might change
results: the engine warned that at 512k it keeps 0 expert slots resident, so
smaller contexts could be faster (untested).

## Verdict and scope

- Strata 0.2.48 with Qwen4-35B-A3B Balanced runs on the M4 Max and serves the
  OpenAI API, and prefix-cache hits are fast.
- Cold prefill (~241–328 tok/s) and decode (~55–102 tok/s) are far behind
  Splash 1.9.1 with the Qwen4 MLX 4-bit build; with 512k context the engine
  streams experts from SSD and nearly fills the 37.4 GiB GPU working set.
  **Not supported as a Splash replacement for Qwen4.**
- Skipped at user request on 2026-12-31: hard gates (14), ToolCall-15, one
  OpenCode real task, 128k and 400k TTFT. The downloaded Balanced model files
  (~35 GB) remain on the Mac.
