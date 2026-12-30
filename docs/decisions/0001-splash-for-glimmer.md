# ADR 0001 — Use Splash for Muse Glimmer 1.5 on the M4 Max Mac

Status: Accepted (validated locally on M4 Max 48 GB) — 2026-12-23

## Context

- Hardware: MacBook M4 Max 48 GB, macOS 26.4+, controlled from a Windows PC.
- Primary model: Muse Glimmer 1.5 30B (~18.6 GB MLX 4-bit), best published coding/agent scores among models fitting 48 GB, but dense and slow to read prompts.
- Published M4 Max 64 GB comparison with the Shiftedx MLX build:
  - Splash 1.9.0 + DFlash2: ~95 tok/s avg, 532 tok/s prefill, 21.5 s TTFT on 10.7k agent prompt.
  - oMLX 0.8.7 + DFlash2 block 8: 66 tok/s, 251 tok/s prefill, 43.3 s TTFT.
  - No draft: ~30 tok/s.
- Splash requires macOS 26.4+ and M3+, both satisfied by the M4 Max; Glimmer supported since Splash 1.9.0; DFlash2 draft auto-installs.
- Risk: tool-calling issue on the community `splash-m1` fork (never emits structured `tool_calls` with Glimmer MLX); same weights worked on oMLX 0.8.7.

## Decision

Use **Splash 1.9.1+** as the primary engine for Muse Glimmer 1.5 (`Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX`) with `--reasoning-effort low`, persistent prefix cache, model kept loaded, and memory cap 28G.

Use **oMLX 0.8.9+** as the fallback/alternative engine, including for the TTFT experiment (`a8_prefill_enabled`).

## Consequences

- Positive: fastest available prefill and decode for Glimmer on Apple Silicon; Neural Engine prefill; persistent cache; simple Homebrew/DMG install.
- Negative/risks: verify structured tool calls with the official build on M4 Max; Splash cache namespace can cold-start on version upgrades; INT8 prefill flag is experimental and untested on M4 Max.
- Mitigation: Phase 3/5 validation in the initial setup plan; keep same weights and model settings ready for oMLX fallback; document measured results in `docs/benchmarks/results/`.
- Local validation (2026-12-23): Splash 1.9.1 beat oMLX 0.8.9 on the same 10.4k-token prompt (22.2 s vs 51.5 s cold TTFT; 107-115 vs 58-85 tok/s decode). A8 prefill gave no speed-up on the M4.
- Local long-context validation (2026-12-24, macOS 27.3.1): Glimmer on Splash 1.9.1 accepted a 399,661-token prompt with 23.1 GB peak memory (under the 28G cap, int8 KV). Cold TTFT was 163.5 s at 64k, 464.1 s at 128k and 2,364.8 s (~39.4 min) at 400k; prefill fell from 468 to 169 tok/s and decode from ~107 to ~49 tok/s, while warm prefix-cache hits stayed ~0.5 s. No decision change: Splash remains the engine for Glimmer; the numbers support routing prompts above ~64k to Qwen4 if prefill speed matters.

## Alternatives considered

| Engine | Why not chosen as primary |
| --- | --- |
| oMLX 0.8.9 | Slower with Glimmer in published M4 Max comparison; might win on prefill with A8 prefill — to be benchmarked locally as an alternative |
| Strata 0.2.39+ | No M4 Max Glimmer measurements; engine-specific packages; better fit for Qwen4/Inkling tests |
| llama.cpp | Slowest prefill/long-context engine in published comparisons; compatibility fallback only |
| MTPLX | Self-reported benchmarks, Inkling-focused |
| Splash M1 fork | Only for M1/M2; reported Glimmer tool-call bug |

## Model selection addendum (2026-12-30)

The model-selection round closed in [ADR 0002](0002-opencode-backend-glimmer.md):
Muse Glimmer 1.5 30B on Splash remains the primary OpenCode backend (composite
score 81.83 vs 76.71 Inkling 2 Mini, 46.63 Qwen4-35B-A3B; Cascade-3 not
scored). This ADR's engine decision is unchanged.

## References

- [Models: Muse Glimmer 1.5](../models/muse-glimmer-1.5.md)
- [Engines comparison](../engines/comparison.md)
- [Published benchmarks](../benchmarks/published.md)
- [Initial setup plan](../plans/2026-12-23-initial-setup.md)