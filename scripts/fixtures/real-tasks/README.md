# Real-task fixtures (OpenCode)

Six self-contained Python tasks with deterministic hidden unittest oracles, used in the
model-selection round (2026-12-24). Each task directory has:

- `src/`: the starting files (stubs, or buggy code for RT-03).
- `tests/`: public tests visible to the model (RT-03 only).
- `tests_hidden/`: hidden oracle tests, never shown to the model.
- `prompt.md`: the exact prompt given to OpenCode.

| ID | Task | Kind |
| --- | --- | --- |
| RT-01 | `TTLCache` with TTL and LRU eviction | implement |
| RT-02 | Log line parser and summarizer | implement |
| RT-03 | Order total pricing bugfix | bugfix |
| RT-04 | Dotted-path config helpers | implement |
| RT-05 | Token-bucket rate limiter | implement |
| RT-06 | Directory tree snapshot and diff | implement |

Run:

- `python scripts/verify_real_tasks.py` checks the oracles locally: each stub fails
  the hidden tests and a reference implementation passes them.
- `python scripts/run_real_tasks.py --model <hf-id> --trials 3 --log <jsonl>` copies one
  fixture per trial into `scratch/real-tasks/runs/`, runs
  `opencode --standalone run --model local-mac/<hf-id> --auto --format json <prompt>`, applies the
  hidden tests and records pass/fail, wall time, tokens and changed files.
  It reads a local OpenCode V2 config from `scratch/opencode-local.json` (see
  `opencode-local.example.json`) and needs `LOCAL_MAC_API_KEY` (any placeholder) set by
  the runner, plus the SSH tunnel on port 8000 and the model served on the Mac.
  `--standalone` starts a private server that inherits `OPENCODE_CONFIG`; the shared
  background service does not pick up per-invocation provider config.

These are synthetic implementation tasks, not real-repository replays; they exercise
instruction following, multi-file edits and exact APIs through the OpenCode harness.
