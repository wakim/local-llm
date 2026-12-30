# T27 - Run DeepSeek V4.1 Flash (OpenCode Go) as a cloud baseline

Issue: https://github.com/wakim/local-llm/issues/29 (T27), opened 2026-12-30.
Outside the model-selection round: T19/ADR 0002 keep the local choice
(Muse Glimmer 1.5 30B on Splash). This task is a cloud reference baseline, not
a local candidate: closed weights, no engine, no quantization, no peak memory,
and the provider can change routing or weights without notice.

## Why

T25 (Magnitude EQ4) runs the full local battery in about 1.5-2 hours and the
local quality numbers (Glimmer 15/18 real tasks, ToolCall-15 93/100,
coding-agent-bench 794.7/900, LAE 93.3% runner) have no external reference
point. DeepSeek V4.1 Flash is a strong cloud model available natively in
OpenCode Go (`opencode-go/deepseek-v4.1-flash`, "DeepSeek V4.1 Flash 1214",
variants `low`/`high`/`max`, active on 2026-12-30). The user will provide an
API key for OpenCode Go.

## What is comparable and what is not

Comparable (quality):
- hard gates 14 (excluding `stability`, which needs the Splash `/status`
  endpoint and fails on every non-Splash backend; 13/14 ceiling recorded as a
  harness limitation, as with Magnitude/oMLX);
- ToolCall-15, coding-agent-bench v4 x 3, local-agent-evals runner / briefing
  / shuffle x 3;
- own real tasks RT-01..RT-06 x 3 trials through OpenCode;
- vision smoke only if the model accepts image input.

Not comparable (do not mix into local tables):
- cold/warm TTFT, prefill/decode tok/s and prefix cache: the server is remote
  (network, queueing, batching, provider cache). Optional informational run of
  `bench_ttft.py` at 1k/5k/10k/30k can be recorded in the cloud report only,
  never in `ttft-*.csv` comparisons;
- peak memory: `bench_ttft.py` returns n/a (no `/status`);
- no model reload between sizes; a 400k prompt is limited by the context
  window confirmed in step 1.

## Pre-declared settings

- Model ref: `opencode-go/deepseek-v4.1-flash` (1214), variant `low` for
  parity with the local baseline's `--reasoning-effort low`. Record the
  variant, date, provider price and exact model id in the report; if the API
  does not honor the variant choice, record that and keep the default.
- Sampling: temperature 0 for gates and ToolCall-15; same suite defaults as
  T15/T25 for coding-agent-bench and local-agent-evals (runner 3 runs,
  tool-temp 0.2, `--think false`; briefing/shuffle 3 runs).
- Real tasks: same fixtures/oracles and `--standalone` OpenCode runner, 6 tasks
  x 3 trials, timeout 900 s.
- Cost guard: estimate from published prices (US$ 0.15/M input, 0.60/M output,
  0.003/M cache read; T15 median ~163k input tokens/trial including cache reads)
  before each step, respect rate limits with exponential backoff, stop and
  report if quota/rate limits block a step. Expected total is a few dollars.

## Plan

1. **Key and endpoint check (user provides the key).** Store the key in an
   environment variable or local untracked file outside git (never in
   `opencode.json`, logs, docs or scratch artifacts). Confirm the
   OpenAI-compatible base URL, `GET /v1/models`, model id, context window,
   vision support and how the `low`/`high`/`max` variant and reasoning
   effort are passed. Record the results in the plan/report.
2. **Auth proxy.** Add a scratch helper (like
   `scratch/t25/magnitude-v1-proxy.py`) that forwards `/v1/*` to OpenCode Go
   and injects the Authorization header (and optional `reasoning_effort`),
   because `hard_gates.py`, `bench_ttft.py`, `vision_smoke.py` and the suites
   take only `--base-url`/`--model` (no API key flag). Keep the helper out of
   the committed tree or add an option cleanly if a repo script is changed;
   prefer the smallest change.
3. **Hard gates.** Run `scripts/hard_gates.py --base-url <proxy> --model <id>`
   with needles 8k/32k/128k if the context window fits ~123k tokens (otherwise
   record 128k as n/a by context limit). Expect `stability` to fail without
   `/status`; verify all functional gates.
4. **Quality suites on the Mac.** Run ToolCall-15 (temp 0, `--json`),
   coding-agent-bench v4 x 3 and local-agent-evals runner/briefing/shuffle x 3
   in `~/llm/suites`. If the suites cannot send an API key, run the proxy on
   the Mac or reach the PC proxy via a reverse SSH tunnel
   (`ssh -R 18000:127.0.0.1:8000 macbook`), keeping the model id and
   `llamacpp:` label consistent. Save artifacts under `scratch/t27/` and copy
   raw JSON to `docs/benchmarks/results/`.
5. **Own real tasks.** Run `scripts/run_real_tasks.py` for RT-01..RT-06 x 3
   with the native `opencode-go/deepseek-v4.1-flash` model. Extend the runner
   with a minimal option to choose provider/model ref (it currently hardcodes
   `local-mac/<model>` and sets `LOCAL_MAC_API_KEY=local`), preserving the
   local behavior for existing runs; keep `--standalone`. Log
   `scratch/t27/real-tasks-deepseek-v41-flash.jsonl`.
6. **Vision (conditional).** If step 1 confirms image input, run
   `scripts/vision_smoke.py` through the proxy; otherwise record n/a.
7. **Optional latency reference.** If useful, run `bench_ttft.py` at
   1k/5k/10k/30k within the context window and record it in the cloud report
   only as API latency, clearly labeled non-comparable. Do not write to local
   `ttft-*.csv` files.
8. **Report and compare.** Write `docs/benchmarks/results/deepseek-v41-flash-cloud.md`
   with model id, variant, date, prices/cost estimate, endpoint provenance
   (no secrets), hard gates (with `stability` harness note), suites, real
   tasks pass/total and pass^3, latency notes, and a side-by-side comparison
   with Glimmer T15/T25 and the cloud caveats. Update
   `docs/benchmarks/results/README.md` (cloud baseline section) and this plan.
9. **Cleanup.** Remove/stop the proxy and tunnel; ensure no key, token or
   Authorization header is present in committed files, logs or artifacts
   (`git grep -i` check before commit); confirm the repo stays clean.

## Open risks

- OpenCode Go API terms/endpoint may require a different auth scheme (OAuth
  session vs API key); if only the interactive OpenCode client can reach the
  model, document the limitation and run only the real-tasks step via native
  OpenCode, marking direct-API steps as n/a.
- The provider may ignore temperature 0 or variant hints, or throttle/reject
  128k contexts; record the actual behavior instead of retrying thresholds.
- Model version/routing can change during the run; pin the model id and record
  the date/time of each step.
- Cost/quota can be consumed by 18 real task trials at large contexts; the
  user-provided key should be scoped/limited if possible.

## Steps

- [ ] Receive the OpenCode Go API key from the user (not stored in git).
- [ ] Confirm base URL, `/v1/models`, context window, vision, variant/effort
  handling and pricing; record in the report header.
- [ ] Add the auth proxy helper and smoke test `/v1/models` + one chat call.
- [ ] Hard gates (needles 8k/32k/128k if context allows) and save JSON.
- [ ] Suites on the Mac (ToolCall-15, coding-agent-bench v4 x 3, LAE x 3).
- [ ] Runner tweak for provider/model ref + real tasks RT-01..RT-06 x 3.
- [ ] Vision smoke if supported; otherwise n/a.
- [ ] Optional cloud-latency reference (separate, non-comparable).
- [ ] Report `docs/benchmarks/results/deepseek-v41-flash-cloud.md`, results
  README update, secret scan and cleanup.

## Done when

`docs/benchmarks/results/deepseek-v41-flash-cloud.md` exists with the
pre-declared quality steps completed (or n/a with reason), raw artifacts
copied, no secrets anywhere in the repo, and the comparison against Glimmer
T15/T25 is documented without changing ADR 0002 or the local ranking.
