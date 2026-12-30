# ADR 0002 — Muse Glimmer 1.5 30B on Splash as the OpenCode backend

Status: Accepted — 2026-12-30. Closes T19 ([#20](https://github.com/wakim/local-llm/issues/20)).

## Context

The model-selection round (T15-T20, plan
[2026-12-24-model-selection.md](../plans/2026-12-24-model-selection.md)) ran the
protocol in [model-validation.md](../guides/model-validation.md) on four roster
models against an OpenAI-compatible endpoint on the M4 Max 48 GB, consumed by
OpenCode 2.6.7 on the Windows PC through the SSH tunnel. Raw results are in
[model-selection.md](../benchmarks/results/model-selection.md).

Roster outcome: Muse Glimmer 1.5 30B, Inkling 2 Mini and Qwen4-35B-A3B completed
every test; Nemotron-Labs Cascade-3 30B-A3B was stopped as not eligible
(quality far below, real tasks looping, prompt-injection hijacks in shuffle).
Outside the round, Nanbeige4.3-33B (T22) and Thinkingless (T23) have no
composite score.

## Decision rule

```
Hard gates: must pass (otherwise not eligible as primary)
Score = 50% own real tasks solved
      + 30% deterministic suites (mean of ToolCall-15, coding-agent-bench,
            local-agent-evals runner, each as % of its max)
      + 20% time per solved task (fastest eligible model / model time)
```

A difference of 1-2 points is a tie resolved in favour of the faster model.
Own real tasks solved is the fraction of the 18 OpenCode trials (6 tasks x 3)
that passed; pass^3 and raw suite rates are reported next to the score.

## Composite score

| Model | Hard gates | Real tasks (50%) | Suites (30%) | Time (20%) | **Score** |
| --- | --- | ---: | ---: | ---: | ---: |
| **Muse Glimmer 1.5 30B** | 14/14 | 15/18 = 83.3% → 41.67 | 91.53% → 27.46 | 58.27 s → 63.5% → 12.70 | **81.83** |
| Inkling 2 Mini | 14/14 | 11/18 = 61.1% → 30.56 | 87.19% → 26.16 | 37.01 s → 100% → 20.00 | **76.71** |
| Qwen4-35B-A3B | 14/14 | 6/18 = 33.3% → 16.67 | 73.96% → 22.19 | 95.13 s → 38.9% → 7.78 | **46.63** |
| Nemotron Cascade-3 | 13/14 (oMLX `/status`) | stopped | stopped | not run | no score (not eligible) |

Suite components (each % of max):

| Model | ToolCall-15 | coding-agent-bench v4 (3-run mean) | local-agent-evals runner | Suite mean |
| --- | ---: | ---: | ---: | ---: |
| Muse Glimmer 1.5 | 93/100 | 88.3% (794.7/900) | 93.3% | 91.53% |
| Inkling 2 Mini | 93/100 | 77.1% (693.7/900) | 91.5% | 87.19% |
| Qwen4-35B-A3B | 93/100 | 62.2% | 66.7% | 73.96% |

Time is the mean wall time of solved trials (passed only): Glimmer 58.27 s
(median 58.0), Inkling 37.01 s (median 30.4, fastest), Qwen4 95.13 s (median
68.3, only 6 solved trials). All models ran the same OpenCode harness through
the same SSH tunnel.

Raw pass rates next to the score:

| Model | pass^3 tasks | local-agent-evals briefing / shuffle | Vision | Speed (agent ~10k) | Long context |
| --- | --- | --- | --- | --- | --- |
| Muse Glimmer 1.5 | 5/6 | 12/12 / 6/6 | 15/15 | 104-108 tok/s, 22.2 s cold TTFT | 400k (23.1 GB) |
| Inkling 2 Mini | 3/6 | 12/12 / 6/6 | 15/15 | 115-145 tok/s, 8.9 s | 442,916 tokens (25.2 GB, 1,288.6 s cold TTFT) |
| Qwen4-35B-A3B | 1/6 | 11/12 / 6/6 | 15/15 | 128-177 tok/s, 5.7 s | 447,598 tokens (25.8 GB) |

## Decision

1. **Primary backend: Muse Glimmer 1.5 30B** (`Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX`)
   served by **Splash 1.9.1** on the Mac, `--reasoning-effort low
   --persistent-cache --idle-release off --max-memory 28G`, consumed by
   OpenCode on the PC through `ssh -N -L 8000:127.0.0.1:8000 macbook`.
   It leads by 5.1 points over Inkling (above the 1-2 point tie threshold),
   wins real tasks 15/18 vs 11/18, coding-agent-bench 88.3% vs 77.1%, and has
   the best local-agent-evals runner; the slower wall time (63.5% of Inkling's
   speed score) is already priced into the 20% time component. ADR 0001 on the
   engine remains valid.
2. **Speed and very-long-context route: Qwen4-35B-A3B on Splash** (with the
   DFlash2 draft, `--max-memory 36G`) when prompt prefill speed or >200k
   context matters more than the quality gap; it is 2-3x faster than Glimmer
   and handles 447,598 tokens at 25.8 GB.
3. **Fallback / lighter option: Inkling 2 Mini on Splash** when a faster
   answer is needed with a modest quality drop; it is the fastest solver on
   the real tasks and ties Glimmer on ToolCall-15 and briefing/shuffle.
4. **Cascade-3 is not eligible** (stopped, no composite score); Nanbeige4.3-33B
   and Thinkingless stay outside the round without a composite score.

## Caveats and sensitivity

- `local-agent-evals` is stochastic at tool temperature 0.2: Glimmer's runner
  scored 100% once on the PC and 93.3% on the Mac (recorded). Using 100% moves
  Glimmer from 81.83 to 82.50; ranking unchanged.
- The time component is sensitive to the statistic: with median solved-trial
  time instead of mean, Glimmer is 79.61, Inkling 76.71 and Qwen4 47.76;
  Glimmer still leads by 2.9 points.
- Using pass^3 instead of per-trial solve rate for the 50% component gives
  Glimmer 81.83, Inkling 71.16, Qwen4 38.30; ranking unchanged.
- Qwen4's time score rests on only 6 solved trials; Cascade-3 ran on oMLX, a
  different engine, and was not scored; GPQA/LiveCodeBench vendor numbers were
  not reproduced.
- Vision is reported but not part of the score; all three scored models
  passed 15/15. Decode/TTFT and long-context results are reported next to the
  score as qualitative routing notes.

## Consequences

- Daily OpenCode use points `local-mac` at the Mac tunnel with Glimmer on
  Splash as the default; no config change is required (provider already set in
  `~/.config/opencode/opencode.json`).
- Future candidates (T25 Magnitude Elastic, T13/T24 Strata, T21 Unsloth
  Qwen4 GGUF) can be screened with the T26 fast battery before challenging
  this decision; the full composite is only recomputed if a candidate clears
  the screening thresholds.
- T19 is complete; the model-selection round is closed.

## References

- [Model selection results](../benchmarks/results/model-selection.md)
- [Test matrix and plan](../plans/2026-12-24-model-selection.md)
- [Validation criteria](../guides/model-validation.md)
- [ADR 0001 — Splash engine for Glimmer](0001-splash-for-glimmer.md)
