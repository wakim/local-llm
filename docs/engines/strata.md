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

## Glimmer 1.5 on Strata (pending, noted 2026-12-23)

As of 2026-12-23 there is **no official `strata-engine` package for Muse Glimmer 1.5**. Only community packages exist: `alesha-pro/Muse-Glimmer-1.5-30B-Uncensored-Strata` (different, uncensored weights) and `Xylolabs/Muse-Glimmer-1.5-30B-Strata-tt-model`. Do not benchmark those as if they were the Shiftedx weights; official packages currently cover Qwen4-35B-A3B, Inkling 2 Mini, Hy4-Flash and NemoChonk.

When an official Glimmer package appears (watch https://huggingface.co/strata-engine):

1. The Strata.app 0.2.40+ bundle ships the terminal CLI: `/Applications/Strata.app/Contents/Resources/control/bin/strata` (own Python, no extra deps).
2. `strata update` fetches the darwin-arm64 engine from the signed feed; `strata scan <package>` says what a downloaded `.strata` file is; `strata downloads add` fetches the missing files.
3. Serve headless: `strata launch --model-path <pkg> --no-tui --port 8000 --access local` (effort low, one model at a time; stop Splash first).
4. Benchmark with the same ~10.7k prompt and `scripts/bench_ttft.py`, save `docs/benchmarks/results/ttft-strata.csv`, and compare with the Splash 1.9.1 baseline.

## Config recommendations from the research session

- Use a **Qwen4 Balanced** (22.6 GB) as primary or test Glimmer package; drafting (MTP/DFlash) on; Qwen4 loop add-on off; reasoning effort medium/high for Inkling code; one model at a time; single concurrent request.
- If long-context speed matters and Splash has issues, Strata is the second option; on M4 Max this is unmeasured.