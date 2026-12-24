# Deterministic model validation

Plan and criteria for choosing which local model to use for daily work as a coding agent. **All tests in this repository run on the Mac, never on the Windows PC.** The PC is only the SSH control plane and tunnel client; the evaluation host is the MacBook Pro M4 Max, with the model served locally on `http://127.0.0.1:8000`.

Status: **hard gates run** for Muse Glimmer 1.5 and Inkling 2 Mini on 2026-12-24 (14/14 each; see [results](../benchmarks/results/hard-gates.md)). The quality suites were cancelled earlier on 2026-12-24 and the work was reopened the same day to choose an OpenCode backend: the full protocol is in progress for Muse Glimmer 1.5, Inkling 2 Mini, Qwen4-35B-A3B and Nemotron-Labs Cascade-3 30B-A3B (see [model-selection.md](../benchmarks/results/model-selection.md) and [2026-12-24-model-selection.md](../plans/2026-12-24-model-selection.md)).

## Current state

What already exists in this repo:

- **Deterministic performance measurements:** TTFT (cold/warm), decode tok/s, prefill tok/s and peak memory, collected with `scripts/bench_ttft.py` for Muse Glimmer 1.5, Inkling 2 Mini and Loyal Puli 30B. See [results](../benchmarks/results/README.md) and [puli-local](../benchmarks/results/puli-local.md).
- **One tool-calling smoke test:** [agent-tool-calls.md](../benchmarks/results/agent-tool-calls.md) validates structured `tool_calls` (auto, required, tool-result loop, no-tool restraint) for Splash 1.9.1 + Inkling 2 Mini, and now the same for Muse Glimmer 1.5.
- **Hard gates:** [hard-gates.md](../benchmarks/results/hard-gates.md) records `scripts/hard_gates.py` results for Splash 1.9.1 + Muse Glimmer 1.5 and Inkling 2 Mini (both 14/14 on 2026-12-24; raw JSON in `hard-gates-glimmer.json` and `hard-gates-inkling.json`).
- **Published vendor/third-party numbers only:** [published.md](../benchmarks/published.md) is not a local oracle.

What is missing: a **programmatic quality oracle** (pass/fail tests on real tasks). Until that runs, we cannot pick the primary model from evidence; the current default is provisional. The quality suites below are being run from 2026-12-24 for the model-selection round (see [model-selection.md](../benchmarks/results/model-selection.md)).

## Principles

- **Deterministic oracle, not an LLM judge.** Every pass/fail comes from a program: unit tests, schema validation, exact-match assertions, exit codes.
- **Pin everything:** engine + version, model repo + revision, quantization, draft model, flags, context length, KV cache format, sampling/temperature, reasoning effort, agent harness + commit, task fixture commit.
- **Same harness for every model:** same system prompt, tool schema, time limit and context. Use OpenCode as the client for the real-task tests, running on the Mac.
- **Repeat and report distribution:** 3 trials per task (consistency), pass rate + time per solved task. Note: LLM generation is not bit-deterministic even at `temperature: 0`; determinism comes from the oracle, fixed configuration and repeated runs.
- **Keep raw traces** (requests, tool calls, diffs, stdout/stderr) so failures can be audited.
- **One model at a time**, Mac on AC power / High Power mode, no heavy background apps, server memory within the 28G cap.
- **Hard gates first:** a model that fails structured tool calling or produces invalid tool JSON is not eligible as the primary coding model, regardless of speed or benchmark scores.

## Criteria

### 1. Hard gates (pass/fail)

| Gate | Check |
| --- | --- |
| OpenAI compatibility | `GET /v1/models`, streaming deltas, final `usage` |
| Structured tool calls | `tool_choice: auto` and `required` return `finish_reason=tool_calls` with valid JSON matching the schema |
| Restraint | `auto` with a no-tool prompt returns `finish_reason=stop` and no `tool_calls` |
| Tool-result loop | Second turn with the tool result produces a final answer and `finish_reason=stop` |
| Multi-step / parallel calls | At least one chained scenario and one multi-call scenario pass |
| Exact context retrieval | Needle retrieval at 8k / 32k / 128k returns the unique exact string |
| Instruction/format | Exact JSON/enum/short-answer checks pass with no extra prose |
| Stability | No crash, OOM or runaway thinking loop within the task timeout |

### 2. Quality (deterministic task oracles)

Run every selected suite with 3 trials per task and record pass/fail, consistency (`pass^3` or count/3), time per solved task and tokens per task.

- **Own real tasks (most important):** 5–10 coding tasks from real repos, hidden tests, base commit pinned. This is the strongest signal for "model to work with".
- **ToolCall-15:** 15 mocked tool-use scenarios across 5 categories.
- **coding-agent-bench:** 9 Python implementation tasks with hidden tests (direct API and/or harness-assisted).
- **local-agent-evals:** deterministic tool/restraint/code-self-heal/math, 12-case briefing and 25-email prompt-injection shuffle.
- **evanwtf/local-llm:** real repository at a pinned commit with the repo's own test suite as oracle, OpenCode as primary harness.

### 3. Efficiency (already measurable)

Cold/warm TTFT per prompt size, decode tok/s, wall seconds per solved task, tokens per task, peak memory.

## Scoring and decision rule

```
Hard gates: must pass (otherwise not eligible as primary)
Score = 50% own real tasks solved
      + 30% deterministic suites (normalized across ToolCall-15,
            coding-agent-bench and local-agent-evals)
      + 20% time per solved task (relative to the fastest eligible model)
```

- A 1–2 point difference is a tie: pick the faster model.
- Report per-suite raw pass rates alongside the composite; do not hide a gate failure inside an average.
- Utility models (vision/grounding, long context) can be assigned secondary roles even if they are not the primary coding model.

**Out of scope for now:** Terminal-Bench-Local Core-19 (~10 h per model). It stays excluded from this round; revisit only if the shorter suites cannot separate the top candidates.

## Tools (selected)

### ToolCall-15

- Repo: <https://github.com/stevibe/ToolCall-15>
- Official BenchLocal Bench Pack; standalone legacy web app in `legacy/web-app`.
- 5 categories × 3 scenarios: tool selection, parameter precision, multi-step chains, restraint/refusal, error recovery. Each scenario scores 2 (pass), 1 (partial), 0 (fail); category max 6; final score is the average of the 5 category percentages, rounded.
- Deterministic: mocked tool results, versioned system prompt/schemas/scoring, default `temperature: 0`. Stores raw traces.
- Run: `git clone https://github.com/stevibe/ToolCall-15 && cd ToolCall-15 && npm install`, then `npm run cli` (or install BenchLocal and the pack from the registry).
- Use as the low-cost screening gate for tool use.

### coding-agent-bench

- Repo: <https://github.com/sipratt-p/coding-agent-bench>
- 9 Python tasks, each /100, hidden tests appended and executed in a subprocess; timeouts/token-cap truncations marked `INCONCLUSIVE` (excluded, not zero).
- Suites: `v2` = 5 core tasks (/500), `tb` = 4 tiebreakers (/400), `v4` = all 9. Two non-comparable modes: direct API (`bench/run_direct.py`) and harness-assisted (`bench/run_prime_tb.py`, `bench/run_cc_tb.py`).
- Requirements: Python 3.10+, OpenAI-compatible `/v1/chat/completions`; stdlib only for the benchmark.
- Example direct run on the Mac: `python3 bench/run_direct.py --base-url http://127.0.0.1:8000 --model <model> --suite v2 --runs 3 --out results/local/<model>_v2.json`.
- Caveats: `code_quality` is a text heuristic (separate from functional tests); direct-API vs harness runs are not comparable; the author's results show harness/engine/quantization effects can exceed model differences.

### local-agent-evals

- Repo: <https://github.com/Benfinkels/local-agent-evals>
- Zero-dependency Python harness (`unittest` pass/fail), works with Ollama or any OpenAI-compatible server via `--api openai --base-url http://127.0.0.1:8000 --models <model>`.
- Suites: `runner.py` (tools, restraint, 2-turn code self-healing, math), `briefing_eval.py` (12-case `pass^3`), `shuffle_eval.py` (25-email prompt-injection shuffle over 6 deterministic layouts).
- Example: `python -m evals.runner --api openai --base-url http://127.0.0.1:8000 --models <model> --runs 3 --tool-temp 0.2`.
- Caveats: its published Inkling result was measured through Ollama with a thinking-mode catch-22; results do not transfer directly to Splash. Treat its suites as local oracles.

### evanwtf/local-llm

- Repo: <https://github.com/evanwtf/local-llm>; recommendations: `RECOMMENDATIONS.md`.
- Closest to the actual job: model + engine + harness, **OpenCode is the primary harness**; the agent gets real work in a real repo at a pinned commit and the repository's own test suite is the oracle (pass/fail, no partial credit, no judge).
- Task sets: standard (restore excised function / small script), replay (undo a real feature commit), hard (replay with hidden tests, re-graded after the trial). Target repos listed upstream: Python `gmail-archive` and Swift `monitor` (macOS only).
- Requirements/commands: `git`, `curl`, `uv`; `uv sync`; `uv run python benchmarks/agent/preflight.py`; `uv run python benchmarks/agent/run.py --backend <name> --client opencode --trials 3`.
- Caveats: heavy setup (engine trees, weights, sandbox targets, hooks); live runs require a clean commit on `main`; speed metric is wall seconds for the whole loop; code quality not measured (hidden-test re-grade is the proxy); report confidence intervals because a perfect 21/21 only establishes ">85%".

### Own real tasks

- Results in [real-tasks.md](../benchmarks/results/real-tasks.md); first run 2026-12-24 for Muse Glimmer 1.5 (15/18, pass^3 5/6).
- 5–10 tasks from the user's actual repos; each task has: pinned base commit, task prompt, hidden test command, timeout, expected files touched, max diff size.
- Same agent (OpenCode), same model endpoint, 3 trials per task; record pass/fail per trial, wall time and tokens for solved tasks.
- Suggested record columns: `date,model,quant,engine,engine_version,harness,task_id,trial,passed,tests_output,time_s,tokens_in,tokens_out,notes`.

## Current model status and gaps

| Model | Performance measured | Tool calling | Quality oracle | Status |
| --- | --- | --- | --- | --- |
| Muse Glimmer 1.5 + Splash | Yes (TTFT, decode, memory; 64k-400k long context) | Validated (smoke test); hard gates 14/14 (2026-12-24) | Suite results + own real tasks 15/18 (2026-12-24) | Provisional default for code/agent work; composite score pending |
| Inkling 2 Mini + Splash | Yes (faster prefill, lower memory) | Validated (smoke test); hard gates 14/14 (2026-12-24) | Not run | Strong fast/vision candidate; weaker published code scores |
| Loyal Puli 30B | Yes (mlx runner, draft and 21k context) | Not testable on this hardware (no tools in the MLX runner; the 16-bit vLLM route exceeds the Mac's 48 GB) | Not run | Experimental; not eligible for agent work yet |
| Qwen4-35B-A3B | Not measured locally | Not validated | Not run | Speed / long-context fallback candidate; not installed |

Vision/screen-grounding smoke test (not part of the scoring suite): Inkling 2 Mini passed 15/15 deterministic checks on a synthetic 1280x720 screenshot ([results](../benchmarks/results/vision-inkling.md)); real screenshots/PDFs and the full validation suite are still pending.

## Execution protocol (for later)

1. Connect from the PC to the Mac (`ssh macbook`); verify the model server on the Mac answers `GET http://127.0.0.1:8000/v1/models`. Run every test command on the Mac (via SSH session), never on the Windows PC.
2. Put the Mac on AC power / High Power mode; stop other heavy apps; serve one model at a time.
3. Record the exact config for the model under test (same fields as the CSV in [benchmarks.md](benchmarks.md)).
4. Run hard gates first: structured tool calls (auto/required/restraint/loop), exact-context retrieval, instruction/format checks. Stop and record failure if a gate fails.
5. Run ToolCall-15, then coding-agent-bench and local-agent-evals; save raw JSON/traces under `docs/benchmarks/results/`.
6. Run the 5–10 own tasks through OpenCode with 3 trials each; save `real-tasks.md`.
7. Compute the score and commit results + a decision note in `docs/decisions/`.
8. Only after the evidence exists, promote the primary model and update ADR 0001 and the README.

## Guardrails checklist

- [ ] No LLM judge in any pass/fail decision.
- [ ] Same agent/harness, prompts, tools, limits and fixtures for every model.
- [ ] Tests run on the Mac only; the Windows PC is used only as SSH control plane.
- [ ] Revisions, flags and sampling pinned and recorded.
- [ ] 3 trials per task; raw traces kept.
- [ ] Hard gates reported separately from the composite score.
- [ ] Repo remains public: no keys, tokens, or real LAN IPs in results.

## Sources

- [ToolCall-15](https://github.com/stevibe/ToolCall-15)
- [coding-agent-bench](https://github.com/sipratt-p/coding-agent-bench)
- [local-agent-evals](https://github.com/Benfinkels/local-agent-evals)
- [evanwtf/local-llm](https://github.com/evanwtf/local-llm)
- [Terminal-Bench-Local Core-19](https://github.com/kyuz0/terminal-bench-mini) — excluded from this round (~10 h/model)
