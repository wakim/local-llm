# Runner self-healing starvation — thinking token budget (2026-12-31)

Exploratory follow-up after T29 ([#31](https://github.com/wakim/local-llm/issues/31),
Agnes 3.1 Flash screening) and the T17 Qwen4 Splash result. Both models failed
the `local-agent-evals` runner track at **66.7%** with self-healing **0/10
starved**: the runner hardcodes `max_tokens=2048` for the self-healing turns
(no CLI flag), and with thinking on the model spent all 2,048 completion
tokens on reasoning with zero code returned.

The question was whether the failure is a model limitation or a harness /
server-configuration artifact. **It is an artifact**: capping thinking on the
server (or disabling it for real) makes both models pass the runner with the
standard runner settings.

## Method

- Suite: `~/llm/suites/local-agent-evals` on the Mac, `python -m evals.runner
  --api openai --base-url http://127.0.0.1:8000 --models <id> --runs 3
  --tool-temp 0.2 --think true|false --output <out>.json` (same command as the
  T26 screening script).
- The runner's self-healing track is a single attempt: composite =
  (tool_calling% + turn2_self_healing% + bayesian_math%) / 3.
- Larger-budget self-healing trials used a wrapper that changed only the
  hardcoded `num_predict` 2048 -> 8192 for the self-healing calls (`think=true`);
  all other runner settings unchanged.
- One model at a time on the Mac. Agnes: llama.cpp b13876, Preyazz IQ4_XS +
  mmproj-F16, context 131072, `--reasoning-effort low --presence-penalty 1.0`.
  Qwen4: Splash 1.9.1, `mlx-community/Qwen4-35B-A3B-4bit` + `incoai/Qwen4-35B-A3B-DFlash2`,
  `--reasoning-effort low --persistent-cache --idle-release off --max-memory 36G`.
- Raw artifacts: `explore-agnes-*.json` and `explore-qwen4-*.json` in this folder.

## Agnes 3.1 Flash (llama.cpp b13876)

| Configuration | Composite | Self-healing | Starved |
| --- | ---: | --- | --- |
| Baseline: server `--reasoning-effort low`, runner `--think true`, 2,048 | 66.7% | 0/10 -> 0/10 | yes (2,048 tokens, 0 code) |
| Server `--reasoning off`, runner `--think false` | 66.7% | 9/10 -> 0/10 | no (turn 1 403 tokens, turn 2 419 tokens; turn 2 failed tests) |
| Thinking on, self-heal budget 8,192 (3 trials) | ~97.8%* | 9/10 -> 9, 10, 9 /10 | no |
| **Server `--reasoning-budget 1024`**, runner `--think true`, 2,048 | **96.7% Unattended Ready** | 9/10 -> 9/10 | no |

\* Average of the 3 budget trials; the standard runner runs self-healing once.
Turn 1 is deterministic at 9/10 and used 3,776 tokens per trial. With the
server budget 1024 the standard runner returned Turn 1 9/10 -> Turn 2 9/10.

## Qwen4-35B-A3B (Splash 1.9.1)

| Configuration | Composite | Self-healing | Starved |
| --- | ---: | --- | --- |
| Server `--reasoning-effort low`, runner `--think false` (T17 config) | 66.7% | 0/10 -> 0/10 | yes (reproduces T17) |
| Server `--reasoning-effort low`, runner `--think true` | 66.7% | 0/10 -> 0/10 | yes |
| Server `--reasoning-effort none`, runner `--think false` | **100.0% Unattended Ready** | 8/10 -> 10/10 | no |
| Thinking on, self-heal budget 8,192 (3 trials) | - | 0/10 -> 9, 10, 0 /10 | turn 1 always starved at 8,192; turn 2 stochastic |
| **Server `--reasoning-effort low --thinking-token-budget 1024`**, runner `--think true` | **100.0% Unattended Ready** | 10/10 -> 10/10 | no |

## Conclusion

- The T17 Qwen4 runner 66.67% was a server-configuration artifact. With
  `--reasoning-effort low` on Splash, the runner's per-request
  `enable_thinking: false` does not disable thinking (it still reasons until
  the 2,048 output cap), so both turns return no code. With thinking truly off
  (`--reasoning-effort none`) or capped (`--thinking-token-budget 1024`),
  Qwen4 reaches 100% on the runner.
- On llama.cpp the same conflict is a hard error in the other direction:
  `--reasoning-effort low` + `enable_thinking=false` returns HTTP 500
  ("Conflicting thinking settings"), so `--think false` only works with
  `--reasoning off`.
- An uncapped thinking budget can starve even a larger self-healing budget
  (Qwen4 turn 1 consumed the full 8,192 tokens in all 3 trials); a server-side
  thinking budget is the reliable fix.
- **Recommended rule amendment for thinking models**: declare the server-side
  thinking budget in the run flags (llama.cpp `--reasoning-budget 1024`;
  Splash `--thinking-token-budget 1024`) or run with thinking truly off
  (`--reasoning off` / `--reasoning-effort none` + `--think false`), and keep
  the runner's 2,048 cap unchanged. Apply the same rule to every model
  compared.
- Record corrections:
  - Agnes T29 verdict stands as pre-declared (screening did not advance).
    Under the amended rule the runner passes (96.7%); a full re-screening with
    the amended flags is required before any advance decision.
  - Qwen4 Splash T17 runner becomes 100% (was 66.7%). Suites average becomes
    (93 + 62.2 + 100) / 3 = 85.07% (was 73.96%) and the composite ~49.95
    (was 46.63); the ranking (Glimmer 81.83 > Inkling 76.71 > Qwen4) is
    unchanged.
