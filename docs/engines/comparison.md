# Engine comparison

| Engine | Platform / requirements | Glimmer 1.5 support | Speed on M4 Max / comparable chip | Best for | Risks / notes |
| --- | --- | --- | --- | --- | --- |
| **Splash 1.9.1+** | macOS 26.4+, Apple M3+ (official); M1/M2 fork | Yes (>= 1.9.0), DFlash2 auto, 1M context, vision | M4 Max 64 GB: ~95 tok/s, 532 tok/s prefill, 21.5 s TTFT for 10.7k (1.9.0) | Primary engine for Glimmer; fastest prefill/decode; coding agents | Validate tool_calls with official build; M1 fork issue #196; experimental INT8 prefill not confirmed on M4 |
| **oMLX 0.8.9+** | macOS 15+, M1-M5, app or brew | Yes (MLX builds, DFlash2 via settings), Prefill Accelerator and A8 prefill | M4 Max: 66 tok/s / 251 prefill with 0.8.7 + DFlash2; 0.8.9 decode faster; A8 prefill +34-54% on M5 Max | Fallback if Splash tool calls fail; polished app + SSD cache; test A8 prefill for TTFT | Needs helper machine for Prefill Accelerator V2 (not our RTX 4050); Glimmer settings manual |
| **Strata (latest at test time; >= 0.2.42)** | macOS (Metal, M1–M5; pure-GGUF loading in 0.2.45+), MIT app, `.strata` packages | Yes from GGUF; Metal blocker fixed in 0.2.42 (AIR v27; 0.2.48/Control 0.1.100 current 2026-12-31) | M4 Max 48 GB, 0.2.48 GSQ-RCO IQ3_S: **50.3 s cold TTFT / 21.6 tok/s decode / 29.2 GB** at ~10.7k (Splash 22.2 s / ~107 tok/s / 20.5 GB); M5 Ultra 512k: 220 tok/s gen, 1m42 prefill | Qwen4/Inkling tests; LAN access + Tailscale | T13 done 2026-12-31: ~2.3x slower prefill, ~4.9x slower decode on M4 Max, not a Splash replacement; T24 Qwen4 queued; vendor quality claims |
| **Magnitude 0.3.59+** | macOS 15+, Windows, Linux; CLI-only headless (signed install, no sudo); custom EQ1–EQ8 quant format | Yes via `magnitudedev/Muse-Glimmer-1.5-30B-Magnitude` EQ2/EQ3/EQ4 (needs Magnitude engine; llama.cpp/Splash cannot load EQ tensors) | M4 Max 48 GB, EQ4: 191 tok/s prefill at 10k (22.2→54.4 s TTFT), 129 tok/s / 990 s at 128k, 82 tok/s / 4,894 s at 400k; decode 15–20 tok/s at 64–128k, 8–10 at 400k; vs Splash 2.1–2.6× slower | Quality experiments where its quant ladder matters; not daily driver | T25: suites equal/better (TC15 100, coding 91.0%, LAE 100%), real tasks 15/18 pass^3 4/6, 3.2× slower; no `/status`; 1M context uses 23.7 GB (28.4 GB RSS at 400k); see [magnitude.md](magnitude.md) |
| **llama.cpp** | Any; `brew upgrade llama.cpp` | GGUF (`meta-models/...:Q4_K`), vision/video from build b13489 | M5 Ultra 512k: 113 tok/s, 4m26 prefill | Compatibility fallback | Slowest prefill/long context |
| **MTPLX** | Mac fork | Inkling-focused | Claims 85 vs 58 tok/s on Inkling (author's own test) | Optional Inkling tuning | Self-reported; limits context per Mac (434k on 48 GB) |
| **Splash M1 fork (paperniuk)** | M1/M2 | Glimmer MLX works | M1 Max: ~37.9 tok/s decode (issue report) | M1/M2 only | Structured tool_calls missing for Glimmer MLX per issue #196 |

## Decision summary

1. **Primary:** Splash 1.9.1 + Shiftedx Glimmer MLX + DFlash2, `--reasoning-effort low`, persistent cache, model kept loaded.
2. **Optimize TTFT:** lean agent prompt/tools, prewarm prefix, test Splash INT8 prefill env flag, and benchmark oMLX 0.8.9 with `a8_prefill_enabled` head-to-head on the M4 Max.
3. **Fallback:** oMLX 0.8.9 if tool calls or stability issues arise.
4. **Long context / quick answers:** Qwen4-35B-A3B (oMLX/Strata), not Glimmer.