# Strata

Mac inference engine and structured package ecosystem by `Niko1221`: https://github.com/Niko1221/Strata (MIT license).

## Why consider it

- Official ready-made `.strata` packages for Glimmer/Qwen4/Inkling; app for Mac.
- `0.2.39+` fixes a bug that gave wrong responses above ~2,000 tokens on Mac (present in 0.2.35-0.2.38, PR #10751); use **>= 0.2.39** at minimum.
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

## Glimmer 1.5 on Strata (noted 2026-12-23)

Glimmer runs on Strata from **GGUF**, not from a `.strata` package: the Strata README lists ISTA-DASLab GSQ-RCO (recommended: IQ2_XS 10.99, IQ2_S 11.81, IQ3_XXS 12.63, IQ3_S 13.44 GB), Unsloth (UD-Q4_K_XL 14.61 GB, NVFP4 15.24 GB, ...), and Meta INT4-Q4_K (14.61 GB), with built-in sidecars DFlash-2 drafter (1.88 GB) and Vision mmproj (Q8_0 2.06 GB / BF16 3.85 GB). There is no official `strata-engine` `.strata` package for Glimmer as of 2026-12-23; the community `alesha-pro/...-Uncensored-Strata` and `Xylolabs/...-tt-model` repos use different weights, so do not benchmark them as the Shiftedx model.

**Blocked upstream on 2026-12-23.** With Strata.app 0.2.40, terminal 0.1.92 and engine 0.1.91 macos-arm64-metal (the newest), the Glimmer engine fails at startup on macOS 26.7.2 (M4 Max): `FAIL MetalCtx: failed to load embedded metallib: This library is using a deployment target (0x00020009) that is not supported on this OS`. Reproduced twice with the official GSQ-RCO-IQ3_S build, which is downloaded and kept; the engine log also shows `ignoring unknown argument in --serve mode: --prompt-cache-spread`.

Upstream blockers (do not retry the engine until these are closed or a newer engine ships):

- [#11178](https://github.com/Niko1221/Strata/issues/11178) - the exact failure: Glimmer 0.1.91 metallib built for macosx27.3.0/AIR v29 fails on macOS 26.x (deployment target 0x00020009)
- [#11184](https://github.com/Niko1221/Strata/issues/11184) - fix: target the macOS deployment target in the Metal compile
- [#11081](https://github.com/Niko1221/Strata/issues/11081) - fix: pass `-mmacosx-version-min` when compiling Metal shaders

Installed on this Mac: Strata.app 0.2.40, terminal/control 0.1.92, Glimmer engine 0.1.91 (macos-arm64-metal). Re-checked the signed feed on 2026-12-23: it still ships `strata-glimmer-0.1.91-macos-arm64-metal` (the 0.1.92 in the feed is the Control, not the engine), so no engine with the fix exists yet. The PR branch only changes `engine/src/glimmer/CMakeLists.txt`; reusing it means rebuilding the engine, which needs full Xcode (the Command Line Tools here have no Metal compiler).

Path to run it:

1. CLI: `/Applications/Strata.app/Contents/Resources/control/bin/strata` (Strata.app 0.2.40+ bundles its own Python 3.12; no extra deps).
2. `strata update` fetches the engine from the signed feed (macos-arm64-metal 0.1.91, ~4 MB).
3. Download the GGUFs from Hugging Face into one folder, `strata scan <folder>` to see what it recognizes, then `strata launch --model-path <gguf> --no-tui --port 8000 --access local` (stop Splash first, one model at a time).
4. Benchmark with the same ~10.7k prompt and `scripts/bench_ttft.py`, save `docs/benchmarks/results/ttft-strata.csv`, and compare with the Splash 1.9.1 baseline.

## Config recommendations from the research session

- Use a **Qwen4 Balanced** (22.6 GB) as primary or test Glimmer package; drafting (MTP/DFlash) on; Qwen4 loop add-on off; reasoning effort medium/high for Inkling code; one model at a time; single concurrent request.
- If long-context speed matters and Splash has issues, Strata is the second option; on M4 Max this is unmeasured.