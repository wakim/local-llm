# Model selection for OpenCode/harness use (2026-12-24)

Goal: pick the best local model to serve as an OpenAI-compatible backend for
OpenCode on the Windows PC through the SSH tunnel, using deterministic tests.

Decisions (2026-12-24):
- Roster: Muse Glimmer 1.5 30B, Inkling 2 Mini, Qwen4-35B-A3B and
  Nemotron-Labs Cascade-3 30B-A3B.
- Qwen4 build approved: `mlx-community/Qwen4-35B-A3B-4bit` (33 GB), Splash 1.9.1.
- Cascade-3 build approved: `mlx-community/Nemotron-Labs-Cascade-3-30B-A3B-MLX-4bit`
  (17.8 GB), served via oMLX because Splash lists no Cascade/nemotron support.
- Harness: OpenCode 2.6.7 on the Windows PC via
  `ssh -N -L 8000:127.0.0.1:8000 macbook`, endpoint `http://127.0.0.1:8000/v1`.
  Inference stays on the M4 Max. Suites run on the Mac; the OpenCode real tasks
  run on the PC through the tunnel (the user's chosen setup).
- Depth: full protocol from `docs/guides/model-validation.md`: hard gates,
  ToolCall-15, coding-agent-bench, local-agent-evals, and 5-10 own tasks
  (3 trials each), scored 50% real tasks / 30% suites / 20% time per solved task.
- Excluded: Mistral 5 Flash and GLM-5.4 Uncensored (do not fit 48 GB); Mistral 5
  Nano 48 GB fork (custom mlx-serve fork, untested on physical 48 GB Macs);
  Loyal Puli 30B (no OpenAI-compatible tool-calling runner on this hardware).

Execution rules: one model at a time, no sudo, Mac on AC/High Power, stop
Splash/MLX and close the SSH tunnel at the end of every session, no real LAN IPs
or keys in the public repo.

## Progress

| Model | Installed | Hard gates | ToolCall-15 | coding-agent-bench | local-agent-evals | Own real tasks |
| --- | --- | --- | --- | --- | --- | --- |
| Muse Glimmer 1.5 | yes | 14/14 (archived) | 93/100 (28/30) | 88.3% mean (812/755/817) | 93.3% runner; briefing 12/12 pass^3; shuffle 6/6 strict | 15/18 (83.3%); pass^3 5/6; median 58.4 s |
| Inkling 2 Mini | yes | 14/14 (archived) | pending | pending | pending | pending |
| Qwen4-35B-A3B | approved, not downloaded | - | - | - | - | - |
| Nemotron Cascade-3 | approved, not downloaded | - | - | - | - | - |

Raw Glimmer results and links: `docs/benchmarks/results/model-selection.md`.

## Environment set up on 2026-12-24

- Suites copied to `~/llm/suites` on the Mac: coding-agent-bench,
  local-agent-evals, ToolCall-15 (clones kept in `scratch/suites` on the PC,
  git-ignored).
- Portable Node 26.15.1 on the Mac: `~/llm/tools/node-v26.15.1-darwin-arm64`
  (ToolCall-15 needs npm; the Mac has no system Node).
- Python 3.12 venv on the Mac for coding-agent-bench: `~/llm/suites/venv`.
- Splash 1.9.1 serving Glimmer with
  `--reasoning-effort low --persistent-cache --idle-release off --max-memory 28G`
  (Mac log: `~/llm/glimmer-selection.log`).
- OpenCode V2 local config (not committed): `scratch/opencode-local.json`,
  provider `local-mac`, model IDs as in `docs/benchmarks/results/model-selection.md`,
  permissions allow read/edit/glob/grep/shell, deny web. Example:
  `scripts/fixtures/real-tasks/opencode-local.example.json`.
- Real-task fixtures: `scripts/fixtures/real-tasks/` (RT-01..RT-06, validated by
  `scripts/verify_real_tasks.py`); runner: `scripts/run_real_tasks.py` (uses
  `opencode --standalone` so the private server inherits `OPENCODE_CONFIG`; the
  global OpenCode config also lists the `local-mac` provider for normal use).

## Notes and pitfalls

- The suite must run on the Mac: coding-agent-bench on Windows failed two
  tasks with `SyntaxError: Non-UTF-8 code` because its temp-file writer uses the
  locale encoding, and hit a file-lock `PermissionError`. Both are runner
  artifacts, not model failures.
- local-agent-evals is stochastic at temperature 0.2: the PC smoke run scored
  100% (self-healing 10/10), the Mac run 93.3% (self-healing 0/10 -> 8/10).
- ToolCall-15 is deterministic at temperature 0 and reproduced identically on
  both machines (93/100).
- `scratch/` is git-ignored; raw suite outputs are copied to
  `docs/benchmarks/results/`.

## Next steps

Tracked as T15-T19 (#16-#20) in [2026-12-23-pending-tasks.md](2026-12-23-pending-tasks.md): T15 Glimmer real tasks (#16), T16 Inkling 2 Mini (#17), T17 Qwen4 (#18), T18 Cascade-3 (#19), T19 composite score and decision note (#20).

1. ~~Run the 6 real tasks for Glimmer via OpenCode on the PC (3 trials each).~~
   Done 2026-12-24: 15/18 (83.3%), pass^3 5/6; see
   [real-tasks.md](../benchmarks/results/real-tasks.md).
2. Download Qwen4 (33 GB) and Cascade-3 (17.8 GB) on the Mac; serve Qwen4 on
   Splash and Cascade-3 on oMLX, run hard gates + suites + real tasks for each.
3. Run hard gates + suites + real tasks for Inkling 2 Mini.
4. Compute the composite score (50% real tasks / 30% suites / 20% time per solved
   task), write a decision note in `docs/decisions/`, update ADR 0001 / README.
