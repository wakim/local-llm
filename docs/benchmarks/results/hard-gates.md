# Deterministic hard gates — Muse Glimmer 1.5 and Inkling 2 Mini

Measured on 2026-12-24 on the MacBook Pro M4 Max 48 GB (macOS 27.3.1), Splash 1.9.1, via the SSH tunnel from the Windows PC with `scripts/hard_gates.py`. Fresh server and clean cache dir per model, flags `--reasoning-effort low --persistent-cache --idle-release off --max-memory 28G`, temperature 0, per-request timeout 1800 s, one run per gate.

Models:

- **Muse Glimmer 1.5**: `Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX` (MLX 4-bit QAD INT4, DFlash2 draft)
- **Inkling 2 Mini**: `lmstudio-community/Inkling-2-Mini-MLX-4bit` (MLX 4-bit affine, DFlash2 draft)

These are the hard gates (section 1) from [model-validation.md](../../guides/model-validation.md). Quality suite results are in [model-selection.md](model-selection.md); per-model status is in the [test matrix](../../plans/2026-12-24-model-selection.md#test-matrix).

## Summary — 14/14 for both models

| Gate | Glimmer 1.5 | Inkling 2 Mini | Check / observed answer |
| --- | ---: | ---: | --- |
| `openai_compat` | ✅ 0.92 s | ✅ 0.59 s | `/v1/models` lists model; streaming content deltas; final usage with prompt/completion/total tokens; `finish_reason=stop` |
| `tool_calls_auto` | ✅ 2.50 s | ✅ 0.54 s | `finish_reason=tool_calls`, one `get_weather({"city":"Sao Paulo","units":"metric"})` |
| `tool_calls_required` | ✅ 1.04 s | ✅ 0.43 s | same valid call with `tool_choice: required` |
| `tool_restraint` | ✅ 0.37 s | ✅ 0.50 s | `"Hello"`, `finish_reason=stop`, no tool calls |
| `tool_result_loop` | ✅ 2.04 s | ✅ 1.07 s | tool result fed back -> final answer mentions 24 °C and partly cloudy, `finish_reason=stop` |
| `multi_step_chained` | ✅ 4.72 s | ✅ 1.96 s | `get_user_city({"user_id":"u-42"})` -> `get_weather({"city":"Recife"})` -> final answer mentions 29 °C |
| `parallel_calls` | ✅ 1.53 s | ✅ 0.77 s | two calls in one response: Sao Paulo (metric) and Tokyo (metric) |
| `format_exact_json` | ✅ 1.17 s | ✅ 0.58 s | direct JSON, no prose/fences: `{"status": "ok", "count": 42}` / `{"status":"ok","count":42}` |
| `format_exact_enum` | ✅ 0.70 s | ✅ 0.42 s | `positive` |
| `format_short_answer` | ✅ 0.48 s | ✅ 0.30 s | `42` |
| `needle_8k` | ✅ 16.98 s | ✅ 8.14 s | exact `CHECK-8K-73QF`; prompt 7,920 / 8,595 tokens |
| `needle_32k` | ✅ 72.68 s | ✅ 31.59 s | exact `CHECK-32K-91XM`; prompt 31,029 / 34,131 tokens |
| `needle_128k` | ✅ 396.72 s | ✅ 188.53 s | exact `CHECK-128K-4ZTR`; prompt 123,479 / 136,290 tokens |
| `stability` | ✅ | ✅ | no truncation or crash, memory pressure normal, thermal fair; peak 21.8 GB / 21.23 GB |

## Notes and limits

- `--target` sizes 8k/32k/128k are approximated at 4.5 chars/token; the actual `prompt_tokens` from each response are the values above (Glimmer ~7.9k/31.0k/123.5k, Inkling ~8.6k/34.1k/136.3k because tokenizers differ).
- Needle prompts share the same filler prefix, so later sizes reused part of the earlier prefix from the in-run cache (e.g. 4,096 cached tokens on Inkling 32k, 4,000 on Glimmer 128k). This does not affect the retrieval result, and these latencies are not a substitute for the cold-prefill measurements in [ttft-splash.csv](ttft-splash.csv).
- The needle prompt asks for a neutral "reference checksum" (not a secret) so the gate tests retrieval rather than refusal behavior.
- Hard gates are pass/fail; one run per gate, temperature 0. The 3-trials rule applies to the quality suites.
- Models not covered: **Loyal Puli 30B** (Splash cannot serve it on 48 GB and its MLX runner has no tool calling, so the tool gates are not testable on this hardware); **Qwen4-35B-A3B** (T17) and **Nemotron Cascade-3** (T18), not installed yet; **GLM-5.4** (upstream blocked, not a local candidate).
- Raw per-gate traces (responses, reasoning, usage, checks): [hard-gates-glimmer.json](hard-gates-glimmer.json) and [hard-gates-inkling.json](hard-gates-inkling.json). Reproduce:

~~~bash
python scripts/hard_gates.py --model <model-id> --json docs/benchmarks/results/hard-gates-<name>.json
~~~

## Other models (raw results, 2026-12-24 to 2026-12-29)

Runs beyond Glimmer and Inkling are recorded in their own raw files; details and comparison are in [model-selection.md](model-selection.md) and [nanbeige4.3-33b.md](nanbeige4.3-33b.md):

| Model | Engine | Passed | Notes | Raw |
| --- | --- | ---: | --- | --- |
| Qwen4-35B-A3B | Splash 1.9.1 | 14/14 | Peak 23.3 GB; needle 8k/32k/128k passed | [hard-gates-qwen4.json](hard-gates-qwen4.json) |
| Nemotron Cascade-3 | oMLX 0.8.9 | 13/14 | `stability` fails because oMLX lacks Splash's `/status` (HTTP 404) | [hard-gates-cascade3.json](hard-gates-cascade3.json) |
| Nanbeige4.3-33B | oMLX 0.8.9 | 12/13 | `stability` fails on oMLX `/status` 404; needles 8k/32k passed, 128k not run; rerun was warm after an SSH tunnel timeout | [hard-gates-nanbeige.json](hard-gates-nanbeige.json) |
