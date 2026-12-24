# Own real tasks — OpenCode through the local Mac endpoint (2026-12-24)

Six self-contained Python tasks with deterministic hidden unittest oracles, run
through OpenCode 2.6.7 on the Windows PC against Splash 1.9.1 on the MacBook Pro
M4 Max 48 GB (model `Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX`, flags
`--reasoning-effort low --persistent-cache --idle-release off --max-memory 28G`).
Each task ran 3 trials in a clean copy of the fixture.

## Method

- Fixtures: `scripts/fixtures/real-tasks/tasks/RT-01`..`RT-06` (see
  [fixtures README](../../../scripts/fixtures/real-tasks/README.md)); each has a
  starting `src/`, the exact `prompt.md`, and hidden unit tests under `tests_hidden/`.
  `scripts/verify_real_tasks.py` checks that the stub fails and a reference solution
  passes every oracle (`ALL_OK`).
- Runner: `scripts/run_real_tasks.py --model Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX --trials 3 --timeout 900`.
  Per trial it copies the fixture to `scratch/real-tasks/runs/`, runs
  `opencode --standalone run --model local-mac/<id> --auto --format json <prompt>`
  with `OPENCODE_CONFIG=scratch/opencode-local.json` (provider `local-mac` ->
  `http://127.0.0.1:8000/v1` through `ssh -N -L 8000:127.0.0.1:8000 macbook`),
  then copies in `tests_hidden/` and grades pass/fail by unittest exit code.
- Tokens come from OpenCode `step_finish` events and are summed over all model
  steps in a trial: `Input tokens` = uncached input + prefix-cache reads
  (the context processed across steps), `Cache read` is the cached subset,
  `Output` is generated text tokens (reasoning tokens are tracked separately:
  median 220, mean 281 per trial). The Mac's persistent prefix cache is active;
  cold-prefill cost is paid once and then reused across steps/trials.
- No LLM judge; one model at a time; timeout 900 s per trial (none hit it).

## Results

**Overall: 15/18 trials passed (83.3%); 5/6 tasks passed all 3 trials (pass^3).**

| Task | Kind | Passed | pass^3 | Median time (s) | Mean time (s) | Median input tokens | Mean input tokens | Median output tokens | Mean output tokens |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| RT-01 TTLCache with TTL/LRU | implement | 3/3 | yes | 58.0 | 59.2 | 201,673 | 201,917 | 1,755 | 1,769.0 |
| RT-02 Log line parser and summarizer | implement | 3/3 | yes | 67.1 | 68.0 | 196,617 | 237,972 | 1,915 | 1,871.0 |
| RT-03 Order total pricing bugfix | bugfix | 3/3 | yes | 44.2 | 45.8 | 83,116 | 112,133 | 999 | 1,125.3 |
| RT-04 Dotted-path config helpers | implement | 0/3 | no | 60.0 | 59.6 | 105,679 | 105,490 | 1,701 | 1,658.0 |
| RT-05 Token-bucket rate limiter | implement | 3/3 | yes | 42.4 | 51.4 | 104,646 | 119,905 | 1,186 | 1,264.3 |
| RT-06 Directory tree snapshot and diff | implement | 3/3 | yes | 70.3 | 66.9 | 234,525 | 212,473 | 1,621 | 1,572.3 |

All 18 trials (including failures):

| Time median (s) | Time mean (s) | Input tokens median | Input tokens mean | Uncached input mean | Cache read mean | Output tokens median | Output tokens mean |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 58.4 | 58.5 | 163,567 | 164,982 | 5,871 | 159,111 | 1,582 | 1,543 |

Solved trials only (15): time median 58.0 s / mean 58.3 s; input tokens median
193,604 / mean 176,880.

### Failure notes

- **RT-04 (0/3):** every trial rewrote a non-dict intermediate with a new dict
  instead of raising `ValueError` as the prompt requires
  (`set_path({"a": 5}, "a.b", 1)` did not raise). Trial 1 also made
  `get_path(cfg, "")` return `None` instead of `cfg`. The model handled the rest
  of the path logic (trial 2 and 3 failed only the non-dict intermediate check).
- No other task failed; all failures are oracle failures, not timeouts or
  runner errors (all agent exit codes 0; every trial changed the expected file).

## Per-trial table

| Task | Trial | Result | Time (s) | Input tokens | Uncached input | Cache read | Output tokens | Changed files |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| RT-01 | 1 | pass | 55.2 | 204,884 | 6,964 | 197,920 | 1,897 | src/cache.py |
| RT-01 | 2 | pass | 58.0 | 201,673 | 6,441 | 195,232 | 1,755 | src/cache.py |
| RT-01 | 3 | pass | 64.5 | 199,194 | 5,690 | 193,504 | 1,655 | src/cache.py |
| RT-02 | 1 | pass | 67.1 | 196,617 | 5,705 | 190,912 | 1,915 | src/logparse.py |
| RT-02 | 2 | pass | 58.8 | 193,604 | 5,860 | 187,744 | 1,542 | src/logparse.py |
| RT-02 | 3 | pass | 78.2 | 323,695 | 8,207 | 315,488 | 2,156 | src/logparse.py |
| RT-03 | 1 | pass | 38.4 | 83,037 | 4,157 | 78,880 | 957 | src/orders.py |
| RT-03 | 2 | pass | 54.8 | 170,245 | 4,773 | 165,472 | 1,420 | src/orders.py |
| RT-03 | 3 | pass | 44.2 | 83,116 | 4,140 | 78,976 | 999 | src/orders.py |
| RT-04 | 1 | fail | 55.0 | 104,899 | 4,259 | 100,640 | 1,458 | src/config.py |
| RT-04 | 2 | fail | 60.0 | 105,679 | 4,047 | 101,632 | 1,701 | src/config.py |
| RT-04 | 3 | fail | 63.8 | 105,891 | 4,035 | 101,856 | 1,815 | src/config.py |
| RT-05 | 1 | pass | 69.4 | 151,334 | 5,222 | 146,112 | 1,441 | src/ratelimit.py |
| RT-05 | 2 | pass | 42.4 | 104,646 | 4,134 | 100,512 | 1,186 | src/ratelimit.py |
| RT-05 | 3 | pass | 42.3 | 103,735 | 4,055 | 99,680 | 1,166 | src/ratelimit.py |
| RT-06 | 1 | pass | 70.3 | 246,006 | 12,022 | 233,984 | 1,800 | src/tree.py |
| RT-06 | 2 | pass | 81.9 | 234,525 | 9,693 | 224,832 | 1,296 | src/tree.py |
| RT-06 | 3 | pass | 48.6 | 156,889 | 6,265 | 150,624 | 1,621 | src/tree.py |

## Raw trace

Per-trial records (pass/fail, wall time, token counts, changed files, agent exit
code, hidden-test tail, final answer tail): [real-tasks-glimmer.jsonl](real-tasks-glimmer.jsonl).

Note: the runner was switched to `opencode --standalone` for this run because the
shared OpenCode background service does not inherit per-invocation
`OPENCODE_CONFIG`; the private server does and uses the same provider config.

## Inkling 2 Mini

Same runner, fixtures and settings, run on 2026-12-24 with `lmstudio-community/Inkling-2-Mini-MLX-4bit`. The sections above describe Muse Glimmer 1.5.

| Task | Passed | pass^3 | Median time | Median input tokens (incl cache) | Median output tokens |
| --- | ---: | --- | ---: | ---: | ---: |
| RT-01 TTLCache with TTL/LRU | 3/3 | yes | 32.5 s | 184,299 | 2,170 |
| RT-02 Log line parser and summarizer | 3/3 | yes | 37.7 s | 282,302 | 1,973 |
| RT-03 Order total pricing bugfix | 3/3 | yes | 24.2 s | 182,464 | 1,820 |
| RT-04 Dotted-path config helpers | 0/3 | no | 24.7 s | 181,264 | 1,615 |
| RT-05 Token-bucket rate limiter | 0/3 | no | 16.9 s | 136,090 | 1,345 |
| RT-06 Directory tree snapshot and diff | 2/3 | no | 30.4 s | 250,303 | 1,805 |

Overall: **11/18 trials passed (61.1%)**, **3/6 tasks pass^3**; wall time median 29.5 s / mean 34.7 s (solved trials: 30.4 / 37.0 s).

Failures: RT-04 (0/3), non-dict intermediates not rejected (the same task Glimmer failed); RT-05 (0/3), `allow(0)` did not raise `ValueError`; RT-06 (1 trial of 3), wrong return shape.

Raw: [real-tasks-inkling.jsonl](real-tasks-inkling.jsonl).
