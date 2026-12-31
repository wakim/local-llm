# Strata

Mac inference engine and structured package ecosystem by `Niko1221`: https://github.com/Niko1221/Strata (MIT license).

**Status 2026-12-31:** Strata 0.2.48 (Control 0.1.100; main engine 0.1.98; Glimmer engine 0.1.99) is installed on the Mac. T13 ([#14](https://github.com/wakim/local-llm/issues/14)) is complete: Glimmer 1.5 GSQ-RCO-IQ3_S runs on macOS 27.3.1, but it is much slower than Splash 1.9.1 on the M4 Max (cold TTFT 50.3 s vs 22.2 s, decode 21.6 vs ~107 tok/s, 29.2 vs 20.5 GB) and is not supported as a Splash replacement; see [strata-glimmer.md](../benchmarks/results/strata-glimmer.md). Qwen4-35B-A3B on Strata is queued as T24 ([#26](https://github.com/wakim/local-llm/issues/26)). Tests use the latest Strata version available at test time.

## Why consider it

- Official ready-made `.strata` packages for Glimmer/Qwen4/Inkling; app for Mac.
- `0.2.42+` fixes the macOS Metal shader target that broke Glimmer on macOS 26.x; at test time run `strata update` and use the **latest version available** (0.2.48 / Control 0.1.100 is current on 2026-12-31; 0.2.47 / Control 0.1.99 was current on 2026-12-30). Use **>= 0.2.39** at minimum for the earlier >2,000-token bug fix (present in 0.2.35-0.2.38, PR #10751).
- Better speed retention than oMLX at long context in one M5 Ultra 96 GB comparison, though behind Splash:

  | Engine | Prompt read (512k context) | Generation |
  | --- | ---: | ---: |
  | Splash | 52 s | 368 tok/s |
  | Strata (0.2.33) | 1 min 42 s | 220 tok/s |
  | oMLX | ~1 min | 117 tok/s |
  | llama.cpp | 4 min 26 s | 113 tok/s |

- Has built-in LAN access with an access key and Tailscale support (docs/TERMINAL_LAUNCH.md).

## Weaknesses / caveats

- Package files are engine-specific; switching to Splash or llama.cpp means downloading another file.
- Mac guide (`docs/MAC.md`) only measured up to 32k context with another model (Qwen3.8); no published M4 Max Glimmer benchmarks.
- Strata's quality claims (e.g., Qwen4 Balanced picks same token as original 96.8%, Inkling SQ-20 lossless) are vendor measurements on their own tests and not directly comparable to ISTA's numbers.
- The recommendation to default to ISTA in Strata's MODELS.md is written for Qwen3.8-Flash-Next, a larger model.

## Glimmer 1.5 on Strata (unblocked 2026-12-29)

Glimmer runs on Strata from **GGUF**, not from a `.strata` package: the Strata README lists ISTA-DASLab GSQ-RCO (recommended: IQ2_XS 10.99, IQ2_S 11.81, IQ3_XXS 12.63, IQ3_S 13.44 GB), Unsloth (UD-Q4_K_XL 14.61 GB, NVFP4 15.24 GB, ...), and Meta INT4-Q4_K (14.61 GB), with built-in sidecars DFlash-2 drafter (1.88 GB) and Vision mmproj (Q8_0 2.06 GB / BF16 3.85 GB). There is no official `strata-engine` `.strata` package for Glimmer as of 2026-12-23; the community `alesha-pro/...-Uncensored-Strata` and `Xylolabs/...-tt-model` repos use different weights, so do not benchmark them as the Shiftedx model.

### Metal blocker fixed in Strata 0.2.42+ (verified 2026-12-29)

On 2026-12-23, Strata.app 0.2.40 with Glimmer engine 0.1.91 failed at startup on macOS 26.7.2 (M4 Max): `FAIL MetalCtx: failed to load embedded metallib: This library is using a deployment target (0x00020009) that is not supported on this OS`. The embedded `glimmer_kernels.metallib` was compiled for `air64_v29-apple-macosx27.3.0` (SDK 27.3), which macOS 26 rejects.

- Issue [#11178](https://github.com/Niko1221/Strata/issues/11178) was closed on 2026-12-24: the maintainer fixed it in **v0.2.42** (`strata-glimmer 0.1.94` Metal) by passing `-mmacosx-version-min=15.0` to the Metal compile, producing AIR v27.
- PR [#11184](https://github.com/Niko1221/Strata/issues/11184) (same fix) is closed; PR [#11081](https://github.com/Niko1221/Strata/issues/11081) is still open but redundant.
- **v0.2.45 ships engine 0.1.97**. Checked the `strata-glimmer-0.1.97-macos-arm64-metal.tar.gz` asset on 2026-12-29: its `glimmer_kernels.metallib` targets `air64_v27-apple-macosx15.0.0`, so it loads on macOS 26.x/27.x.
- **v0.2.47 (released 2026-12-30) ships engine/Control 0.1.99**: adds all-GPU Dynamic Vision and speed/long-context upgrades for Qwen4-35B-A3B, Muse-Glimmer-1.5, Inkling-2-Mini, Mistral 5 Nano, Hy4.1-Flash and DeepSeek-V4.1.
- 0.2.45 also brings pure-GGUF loading on Apple Silicon (no `--pack`), zero-copy unified memory loading, "full M1–M4 compatibility", a redesigned desktop app, built-in 4-stage benchmark, desktop-safe 70% CPU Vision cap, and Glimmer 1.5 speedups (M5 Max numbers only; no M4 Max data).
- Windows gets official WinGet support (`winget install Niko1221.Strata`), plus NVIDIA/AMD/Intel Arc GPU support; not needed for this Mac benchmark.

Updated on this Mac on 2026-12-30: `strata update --yes --app` installed Control 0.1.99 and engines 0.1.98 (main) / 0.1.99 (Glimmer) and downloaded/verified the app 0.2.47 installer (`~/.local/share/strata/components/.updates/app/Strata.app.tar.gz`, not installed yet; the `/Applications/Strata.app` bundle is still 0.2.40). The CLI at `/Applications/Strata.app/Contents/Resources/control/bin/strata` reports `strata 0.2.47 (build 0.1.99)`. Glimmer GSQ-RCO-IQ3_S launched and served on macOS 27.3.1 (`strata launch --model GSQ-RCO-IQ3_S --family glimmer --context 32k --drafting auto --parallel 1 --tune skip --no-tui --yes --port 8000 --access local`).

On 2026-12-31 `strata update --yes` moved Control to 0.1.100 (Strata 0.2.48); main engine 0.1.98 and Glimmer engine 0.1.99 were already current in the feed. **T13 ran and closed the same day:** Glimmer GSQ-RCO-IQ3_S served on macOS 27.3.1 with DFlash2 and a 32k fp16 KV cache. At the ~10.7k agent prompt, cold TTFT was **50.284 s** (206 tok/s prefill) vs 22.194 s (468 tok/s) on Splash 1.9.1, cached TTFT 0.349–0.371 s vs 0.24 s, decode **21.6 tok/s** vs 104–108 tok/s, and device memory **29.20 GiB** vs 20.5–20.6 GB. Verdict: engine works but is ~2.3x slower at prefill and ~4.9x slower at decode; not supported as a Splash replacement. Report: [strata-glimmer.md](../benchmarks/results/strata-glimmer.md); raw: [ttft-strata.csv](../benchmarks/results/ttft-strata.csv).

### Path to run it (T13)

1. CLI: `/Applications/Strata.app/Contents/Resources/control/bin/strata` (Strata.app 0.2.40+ bundles its own Python 3.12; no extra deps).
2. `strata update` fetches the latest engine from the signed feed (0.1.99 is current on 2026-12-30, ~4 MB; use the latest at test time).
3. Use the GSQ-RCO-IQ3_S Glimmer GGUF already downloaded and kept on the Mac (or download GGUFs from Hugging Face into one folder), `strata scan <folder>` to see what it recognizes, then `strata launch --model-path <gguf> --no-tui --port 8000 --access local` (stop Splash first, one model at a time).
4. Benchmark with the same ~10.7k prompt and `scripts/bench_ttft.py`, save `docs/benchmarks/results/ttft-strata.csv`, and compare with the Splash 1.9.1 baseline.

Qwen4-35B-A3B on Strata is queued as T24 ([#26](https://github.com/wakim/local-llm/issues/26), plan [2026-12-29-qwen4-strata.md](../plans/2026-12-29-qwen4-strata.md)) after T13.

## Config recommendations from the research session

- Use a **Qwen4 Balanced** (22.6 GB) as primary or test Glimmer package; drafting (MTP/DFlash) on; Qwen4 loop add-on off; reasoning effort medium/high for Inkling code; one model at a time; single concurrent request.
- If long-context speed matters and Splash has issues, Strata is the second option; on M4 Max this is unmeasured.