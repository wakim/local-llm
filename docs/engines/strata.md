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

## Config recommendations from the research session

- Use a **Qwen4 Balanced** (22.6 GB) as primary or test Glimmer package; drafting (MTP/DFlash) on; Qwen4 loop add-on off; reasoning effort medium/high for Inkling code; one model at a time; single concurrent request.
- If long-context speed matters and Splash has issues, Strata is the second option; on M4 Max this is unmeasured.