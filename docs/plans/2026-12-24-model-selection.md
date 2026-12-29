# Model selection: every test on every model

Goal: pick the best local model to serve as an OpenAI-compatible backend for
OpenCode on the Windows PC through the SSH tunnel, using deterministic tests.

Scope (user decision, 2026-12-24): run **every test on every model in the
roster**. This file is the single source of truth for what ran and what is
missing. Scores live in [model-selection.md](../benchmarks/results/model-selection.md),
the test definitions in [model-validation.md](../guides/model-validation.md).

## Test matrix

`done` = recorded under `docs/benchmarks/results/`; `todo` = still to run;
`n/a` = the model cannot take the test;
`stopped` / `not run` = dropped by user decision.

| # | Test | Muse Glimmer 1.5 | Inkling 2 Mini | Qwen4-35B-A3B | Nemotron Cascade-3 |
| --- | --- | --- | --- | --- | --- |
| 0 | Installed on the Mac | done | done | done | done |
| 1 | Hard gates (14) | done, 14/14 | done, 14/14 | done, 14/14 | 13/14 (harness limit) |
| 2 | ToolCall-15 | done, 93/100 | done, 93/100 | done, 93/100 | done, 70/100 |
| 3 | coding-agent-bench v4, 3 runs | done, 88.3% mean | done, 77.1% mean | todo (2 of 3 runs) | done, 59.9% mean |
| 4 | local-agent-evals: runner, briefing, shuffle | done, 93.3% / 12/12 / 6/6 | done, 91.5% / 12/12 / 6/6 | todo | done, 73.7% / 6/12 / 0/6 |
| 5 | Own real tasks RT-01..RT-06, 3 trials | done, 15/18 | done, 11/18 | todo | stopped |
| 6 | TTFT, decode, memory: short chat (~1k) | done | done | todo | not run |
| 7 | TTFT, decode, memory: agent ~5k, ~10k, ~30k | done | done | todo | not run |
| 8 | TTFT, decode, memory: agent 64k, 128k, 400k | done | done | todo | not run |
| 9 | Vision smoke test (15 checks) | done, 15/15 | done, 15/15 | done, 15/15 | n/a (text only) |
| | **Issue** | T20 ([#21](https://github.com/wakim/local-llm/issues/21)) | T16 ([#17](https://github.com/wakim/local-llm/issues/17)) | T17 ([#18](https://github.com/wakim/local-llm/issues/18)) | T18 ([#19](https://github.com/wakim/local-llm/issues/19)) |

Tests 1-5 decide the choice: test 1 is pass/fail and tests 2-5 feed the score.
Tests 6-9 are reported next to the score and can justify a secondary role
(long context, vision).

T19 ([#20](https://github.com/wakim/local-llm/issues/20)) closes the round:
composite score (50% own real tasks, 30% suites, 20% time per solved task) and
the decision note.

## Models

| Model | Short name | Build | Engine |
| --- | --- | --- | --- |
| Muse Glimmer 1.5 30B | `glimmer` | `Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX` | Splash 1.9.1 |
| Inkling 2 Mini | `inkling` | `lmstudio-community/Inkling-2-Mini-MLX-4bit` | Splash 1.9.1 |
| Qwen4-35B-A3B | `qwen4` | `mlx-community/Qwen4-35B-A3B-4bit` (download approved) | Splash 1.9.1 |
| Nemotron-Labs Cascade-3 30B-A3B | `cascade3` | `mlx-community/Nemotron-Labs-Cascade-3-30B-A3B-MLX-4bit` (download approved) | oMLX (Splash lists no Cascade support) |

Outside the roster, so not in the matrix:

| Model | Why |
| --- | --- |
| Loyal Puli 30B | No OpenAI-compatible tool-calling runner on this hardware; speed and memory already measured ([puli-local.md](../benchmarks/results/puli-local.md)) |
| Mistral 5 Flash, GLM-5.4 Uncensored | Do not fit in 48 GB |
| Mistral 5 Nano 48 GB fork | Needs a custom mlx-serve fork, untested on physical 48 GB Macs |
| Nanbeige4.3-33B | Tested separately as T22 ([#24](https://github.com/wakim/local-llm/issues/24)) on oMLX oQ4e: ToolCall-15 100/100, gates 12/13, RT-01 timed out, ~21-24 tok/s decode; not a roster change ([results](../benchmarks/results/nanbeige4.3-33b.md)) |

## Where we stopped (2026-12-24)

Paused by the user in the middle of T17 (Qwen4). Everything on the Mac is stopped: no model server, no suites, port 8000 free. Glimmer and Inkling are complete; Cascade-3 is closed as not eligible.

Left for Qwen4, in this order:

1. coding-agent-bench run 3 (restarted from the beginning).
2. local-agent-evals: runner (`--think false`), briefing, shuffle.
3. Own real tasks RT-01..RT-06, 3 trials, 900 s limit.
4. TTFT at 1k, 5k, 10k, 30k, 64k, 128k and 400k, fresh server and cache per size.
5. Record the results, update the matrix, close [#18](https://github.com/wakim/local-llm/issues/18); then T19.

To resume, with the Mac on AC power and `ssh macbook` working, from the repository root in Git Bash:

~~~bash
bash scratch/resume-qwen4.sh > scratch/resume-qwen4.log 2>&1
~~~

That script (git-ignored, on the Windows PC) runs items 1-4 one after the other and uses `~/llm/suites/run-qwen4-resume.sh` on the Mac. It was syntax-checked but has not been run. It appends to `real-tasks-qwen4.jsonl` and `ttft-qwen4.csv`.

Pitfalls seen on 2026-12-24:

- Stop Splash with `pkill -f "[s]erver\.server"` and confirm no `splash/1.9.1` process is left; matching on `splash serve` leaves the old server answering and invalidates TTFT.
- A looping response can last until the client timeout (40 min per task in coding-agent-bench).
- The scripted stop of a timed-out real-task trial has not been exercised by a real timeout yet.

## Order

1. T20: Glimmer vision (done 2026-12-24).
2. T16: Inkling (done 2026-12-24).
3. T18: Cascade-3 (stopped 2026-12-24: not eligible, user decision).
4. T17: Qwen4. Settle the memory configuration first (see below).
5. T19: score and decision note.

## Open risks

- **Qwen4 memory:** the ~33 GB build is larger than the 28G cap used for the
  other models, and the Mac's default GPU limit is about 36 GB. It needs a
  higher `--max-memory`, and the 64k-400k runs may not fit. Record "does not
  fit" as the result if so. A smaller build is a different download and needs
  the user's approval; raising the GPU limit needs `sudo`, so the user runs it.
- **Cascade-3 engine:** oMLX support and tool calling are unverified. If oMLX
  cannot load it, try MLX-LM, the runtime the conversion was tested with.
- **Different engine:** Cascade-3 speed on oMLX is not directly comparable to
  the Splash models; Splash was 2.3x faster than oMLX at Glimmer cold prefill.
  This also affects the 20% time component of the score.

## Where each part runs

- Inference: always on the M4 Max, one model at a time.
- ToolCall-15, coding-agent-bench, local-agent-evals: on the Mac, in `~/llm/suites`.
- Hard gates, `bench_ttft.py` and `vision_smoke.py`: from the PC through the tunnel.
- Own real tasks: OpenCode 2.6.7 on the PC through
  `ssh -N -L 8000:127.0.0.1:8000 macbook`, endpoint `http://127.0.0.1:8000/v1`.

## Rules

- Same settings for every model unless the matrix says otherwise:
  `--reasoning-effort low --persistent-cache --idle-release off --max-memory 28G`
  on Splash. Record any deviation and the closest oMLX equivalent.
- Hard gates first. If a gate fails, record it; the model is not eligible as
  primary, but the remaining tests still run where they can.
- Clean cache dir and fresh server for hard gates and for each cold TTFT size.
- No sudo, Mac on AC/High Power. Stop the server and close the tunnel at the end
  of every session. No real LAN IPs or keys in the public repo.
- Result files in `docs/benchmarks/results/`, using the short names above:
  `hard-gates-<name>.json`, `toolcall15-<name>.json`,
  `coding-agent-bench-<name>_r1..3.json`,
  `local-agent-evals-{runner,briefing,shuffle}-<name>.json`,
  `real-tasks-<name>.jsonl`, `ttft-<name>.csv`, `vision-<name>.json`
  (Glimmer TTFT is in the older `ttft-splash.csv`).
- After each test: save the raw file, update the matrix above and
  `model-selection.md`, and tick the item in the issue.

## Environment (set up 2026-12-24)

- Suites in `~/llm/suites` on the Mac (clones kept in `scratch/suites` on the PC,
  git-ignored).
- Portable Node 26.15.1 on the Mac: `~/llm/tools/node-v26.15.1-darwin-arm64`
  (ToolCall-15 needs npm; the Mac has no system Node).
- Python 3.12 venv on the Mac for coding-agent-bench: `~/llm/suites/venv`.
- OpenCode local config (not committed): `scratch/opencode-local.json`, provider
  `local-mac`; permissions allow read/edit/glob/grep/shell, deny web. Example:
  `scripts/fixtures/real-tasks/opencode-local.example.json`.
- Real-task fixtures: `scripts/fixtures/real-tasks/` (RT-01..RT-06, validated by
  `scripts/verify_real_tasks.py`); runner: `scripts/run_real_tasks.py`, which uses
  `opencode --standalone` so the private server honors `OPENCODE_CONFIG`.

## Notes and pitfalls

- Run coding-agent-bench on the Mac: on Windows two tasks failed with
  `SyntaxError: Non-UTF-8 code` (its temp-file writer uses the locale encoding)
  and one hit a file-lock `PermissionError`. Runner artifacts, not model failures.
- local-agent-evals is stochastic at temperature 0.2: Glimmer scored 100% in the
  PC smoke run (self-healing 10/10) and 93.3% on the Mac (0/10 -> 8/10).
- ToolCall-15 at temperature 0 gave Glimmer the same 93/100 on both machines.
- `bench_ttft.py` defaults describe Glimmer: pass `--model`, `--quant`, `--draft`,
  `--engine`, `--engine-version` and `--flags` for the other models, and
  `--timeout 5400` for 400k. `vision_smoke.py` defaults to Inkling.
