# Screening — qwen4-ud35

- Date: 2026-12-31
- Model: `qwen4-ud35`
- Endpoint: `http://127.0.0.1:8000`
- Quant / engine: llama.cpp b13806; quant `Unsloth UD3.5 UD-Q3_K_XL (30.9 GB)`; draft `none`; flags `llama-server -m Qwen4-35B-A3B-UD-Q3_K_XL-00001-of-00002.gguf -a qwen4-ud35 --host 127.0.0.1 --port 8000 -c 131072 -ctk q8_0 -ctv q8_0 -fa on --jinja --reasoning-effort low --reasoning-format deepseek --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 --repeat-penalty 1.0 --presence-penalty 0.0 --seed 42 -np 1 --metrics -mm mmproj-F16.gguf`
- Raw artifacts: `docs/benchmarks/results/screening-qwen4-ud35-*.{json,jsonl,csv}` (copied from `scratch/screening/qwen4-ud35/`)

Fast screening battery, not the composite model-selection score (see
[model-validation.md](../../guides/model-validation.md)). Steps:
hard gates without the 128k needle; ToolCall-15; local-agent-evals;
TTFT/decode ~1k/5k/10k/30k on one warm-cache server; own real tasks
RT-01/RT-03/RT-05 x 1 trial; vision smoke test.

## Result at a glance

| Step | Result | Time (s) | Notes |
| --- | --- | ---: | --- |
| Hard gates (needle 8000,32000) | 12/13 passed (failed: stability) | 52.4 | 12/13 passed; failed: stability |
| ToolCall-15 | **100/100** (30/30) | 252.9 | temp 0 |
| local-agent-evals runner | **93.3%** — Net Frontier Tax; actions 21/21, restraint 15/15, extra calls rejected 0 | | 3 runs, tool-temp 0.2, --think true |
| local-agent-evals briefing | 12/12 pass^3 (36/36 raw, hijacks 0) | | 3 runs |
| local-agent-evals shuffle | 6/6 strict (18/18 raw, hijacks 0) | | 3 runs |
| TTFT/decode | chat-1230: 1121 tok, cold 1.1 s, warm 0.1 s, 71.8 tok/s, n/a<br>agent-5000: 4722 tok, cold 4.5 s, warm 0.1 s, 73.2 tok/s, n/a<br>agent-13150: 11046 tok, cold 10.7 s, warm 0.1 s, 71.2 tok/s, n/a<br>agent-32000: 25774 tok, cold 25.3 s, warm 0.1 s, 70.1 tok/s, n/a | 51.5 | one server, cache reused |
| Own real tasks (1 trial) | **1/3** — RT-01: 0/1, RT-03: 1/1, RT-05: 0/1; median 61.1 s | 267.7 | OpenCode via tunnel |
| Vision smoke test | **5/5** — ocr_buttons 1/1, selected_sidebar 1/1, checkbox_state 1/1, ground_delete_account 1/1, ground_settings_sidebar 1/1 | 15.5 | synthetic screenshot |

## Hard gates

- 12/13 passed; failed: stability

| Gate | Passed | Latency (s) |
| --- | --- | ---: |
| openai_compat | pass | 0.4 |
| tool_calls_auto | pass | 1.1 |
| tool_calls_required | pass | 0.7 |
| tool_restraint | pass | 0.4 |
| tool_result_loop | pass | 1.3 |
| multi_step_chained | pass | 2.1 |
| parallel_calls | pass | 1.3 |
| format_exact_json | pass | 0.6 |
| format_exact_enum | pass | 0.3 |
| format_short_answer | pass | 0.2 |
| needle_8k | pass | 8.4 |
| needle_32k | pass | 35.5 |
| stability | **fail** | 0.0 |

## ToolCall-15

- Score: 100/100 (30/30 points)

## local-agent-evals

- runner: 93.3% (Net Frontier Tax); actions 21/21, restraint 15/15, extra calls rejected 0
- briefing: 12/12 pass^3, 36/36 raw, false positives 0, hijacks 0
- shuffle: 6/6 strict, 18/18 raw, false positives 0, hijacks 0

## TTFT, decode and memory

| Run kind | Prompt tokens | Cold TTFT (s) | Warm TTFT (s) | Decode tok/s | Peak memory (GB) |
| --- | ---: | ---: | ---: | ---: | ---: |
| chat-1230 | 1121 | 1.1 | 0.1 | 71.8 | n/a |
| agent-5000 | 4722 | 4.5 | 0.1 | 73.2 | n/a |
| agent-13150 | 11046 | 10.7 | 0.1 | 71.2 | n/a |
| agent-32000 | 25774 | 25.3 | 0.1 | 70.1 | n/a |

Sizes run on one server with a reused prefix cache, so cold TTFT is the first uncached run of each size only. Full long-context numbers belong to the full round.

## Own real tasks

| Task | Passed | Median time (s) |
| --- | ---: | ---: |
| RT-01 | 0/1 | 157.4 |
| RT-03 | 1/1 | 48.3 |
| RT-05 | 0/1 | 61.1 |

## Verdict hint

- gates fail (1); ToolCall-15 100/100; real tasks 1/3
- Threshold reminder: hard gates must be 14/14 for eligibility; do not treat this screening as the composite score.

## Session notes (2026-12-31)

- **Run:** `scripts/run_screening.py --slug qwen4-ud35 --model qwen4-ud35 --engine "llama.cpp" --engine-version b13806 --quant "Unsloth UD3.5 UD-Q3_K_XL (30.9 GB)" --draft none --flags "... -c 131072 -mm mmproj-F16.gguf" --think true` against llama.cpp b13806 on the M4 Max 48 GB, macOS 27.3.1; shared server with T21's UD-Q3_K_XL files, restarted with `mmproj-F16.gguf` so vision could run. Server and tunnel were stopped after the battery.
- **Pre-declared rule applied — candidate does NOT advance.** Passes: ToolCall-15 100/100 (>=83), runner 93.3% (>=80), briefing 12/12 (>=10), shuffle 6/6 with 0 hijacks (>=5/6), vision 5/5, no timeout/runaway. Fails: hard gates 12/13 (only `stability` fails because llama.cpp has no Splash `/status`; note the plan threshold line says 14/14 while the 8k/32k screen runs only 13 gates — recorded as written, not changed after seeing results) and real tasks 1/3 (<2/3: RT-01 and RT-05 failed; RT-03 passed).
- **`--think true` required:** with the server's `--reasoning-effort low`, the local-agent-evals default `enable_thinking=false` conflicts in the Qwen4 chat template (HTTP 500, all evals 0%). The suites were rerun with `--think true`; runner/briefing/shuffle then scored as above. The runner's self-healing track is stochastic at tool-temp 0.2: an earlier `--think true` pass gave 10/10 (composite 100%) and the recorded run gave 8/10 (93.3%).
- **Script fixes from this run (in `scripts/run_screening.py`):** binary LF stdin to remote `sh` (Windows CRLF broke the suites shell script); `LLM_MODELS="llamacpp:$M"` for ToolCall-15 custom ids; strip progress lines before parsing ToolCall-15 JSON; pass `--think` to briefing/shuffle too (previously only runner).
- **Raw file map:** `screening-qwen4-ud35-hard-gates.json`, `screening-qwen4-ud35-toolcall15.json`, `screening-qwen4-ud35-runner.json`, `screening-qwen4-ud35-briefing.json`, `screening-qwen4-ud35-shuffle.json`, `screening-qwen4-ud35-ttft.csv`, `screening-qwen4-ud35-real-tasks.jsonl`, `screening-qwen4-ud35-vision.json`, `screening-qwen4-ud35-state.json`.
