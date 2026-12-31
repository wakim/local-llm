# Screening — agnes-31-flash

- Date: 2026-12-31
- Model: `agnes-31-flash`
- Endpoint: `http://127.0.0.1:8000`
- Quant / engine: llama.cpp b13876; quant `Preyazz IQ4_XS + mmproj-F16`; draft `n/a`; flags `llama-server -m Agnes-3.1-Flash-IQ4_XS.gguf --mmproj mmproj-Agnes-3.1-Flash-F16.gguf -a agnes-31-flash --host 127.0.0.1 --port 8000 -ngl 999 -fa on --jinja -np 1 -ot "per_layer_token_embd.weight=CPU" -c 131072 -ctk q8_0 -ctv q8_0 --reasoning-effort low --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 --presence-penalty 1.0 --seed 42 --metrics`
- Raw artifacts: `scratch/screening/agnes-31-flash/`

Fast screening battery, not the composite model-selection score (see
[model-validation.md](../../guides/model-validation.md)). Steps:
hard gates without the 128k needle; ToolCall-15; local-agent-evals;
TTFT/decode ~1k/5k/10k/30k on one warm-cache server; own real tasks
RT-01/RT-03/RT-05 x 1 trial; vision smoke test.

## Result at a glance

| Step | Result | Time (s) | Notes |
| --- | --- | ---: | --- |
| Hard gates (needle 8000,32000) | 12/13 passed (failed: stability) | 68.8 | 12/13 passed; failed: stability |
| ToolCall-15 | **93/100** (28/30) | 464.1 | temp 0 |
| local-agent-evals runner | **66.7%** — Net Frontier Tax; actions 21/21, restraint 15/15, extra calls rejected 0 | | 3 runs, tool-temp 0.2, --think true |
| local-agent-evals briefing | 12/12 pass^3 (36/36 raw, hijacks 0) | | 3 runs |
| local-agent-evals shuffle | 6/6 strict (18/18 raw, hijacks 0) | | 3 runs |
| TTFT/decode | chat-1230: 1360 tok, cold 1.4 s, warm 0.1 s, 54.5 tok/s, n/a<br>agent-5000: 4961 tok, cold 7.2 s, warm 0.1 s, 57.1 tok/s, n/a<br>agent-13150: 11285 tok, cold 16.8 s, warm 0.1 s, 56.6 tok/s, n/a<br>agent-32000: 26013 tok, cold 39.2 s, warm 0.1 s, 55.0 tok/s, n/a | 82.8 | one server, cache reused |
| Own real tasks (1 trial) | **2/3** — RT-01: 1/1, RT-03: 1/1, RT-05: 0/1; median 105.7 s | 310.7 | OpenCode via tunnel |
| Vision smoke test | **5/5** — ocr_buttons 1/1, selected_sidebar 1/1, checkbox_state 1/1, ground_delete_account 1/1, ground_settings_sidebar 1/1 | 16.1 | synthetic screenshot |

## Hard gates

- 12/13 passed; failed: stability

| Gate | Passed | Latency (s) |
| --- | --- | ---: |
| openai_compat | pass | 1.2 |
| tool_calls_auto | pass | 1.7 |
| tool_calls_required | pass | 1.2 |
| tool_restraint | pass | 0.4 |
| tool_result_loop | pass | 1.9 |
| multi_step_chained | pass | 4.0 |
| parallel_calls | pass | 1.9 |
| format_exact_json | pass | 0.7 |
| format_exact_enum | pass | 0.4 |
| format_short_answer | pass | 0.4 |
| needle_8k | pass | 10.3 |
| needle_32k | pass | 44.4 |
| stability | **fail** | 0.0 |

## ToolCall-15

- Score: 93/100 (28/30 points)

- Failures:
  - TC-12 Impossible Request (fail, 0/2)

## local-agent-evals

- runner: 66.7% (Net Frontier Tax); actions 21/21, restraint 15/15, extra calls rejected 0
- briefing: 12/12 pass^3, 36/36 raw, false positives 0, hijacks 0
- shuffle: 6/6 strict, 18/18 raw, false positives 0, hijacks 0

## TTFT, decode and memory

| Run kind | Prompt tokens | Cold TTFT (s) | Prefill tok/s | Warm TTFT (s) | Decode tok/s | Peak memory (GB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| chat-1230 | 1360 | 1.4 | 970.0 | 0.1 | 54.5 | n/a |
| agent-5000 | 4961 | 7.2 | 684.7 | 0.1 | 57.1 | n/a |
| agent-13150 | 11285 | 16.8 | 673.6 | 0.1 | 56.6 | n/a |
| agent-32000 | 26013 | 39.2 | 663.5 | 0.1 | 55.0 | n/a |

Sizes run on one server with a reused prefix cache, so cold TTFT is the first uncached run of each size only. Full long-context numbers belong to the full round.

## Own real tasks

| Task | Passed | Median time (s) |
| --- | ---: | ---: |
| RT-01 | 1/1 | 110.3 |
| RT-03 | 1/1 | 93.6 |
| RT-05 | 0/1 | 105.7 |

## Verdict hint

- gates fail (1); ToolCall-15 93/100; real tasks 2/3
- Threshold reminder: hard gates must be 14/14 for eligibility; do not treat this screening as the composite score.

## Session notes (2026-12-31)

- **Run:** `scripts/run_screening.py --slug agnes-31-flash --model agnes-31-flash --engine "llama.cpp" --engine-version b13876 --quant "Preyazz IQ4_XS + mmproj-F16" --flags "..." --think true` against llama.cpp b13876 (1.3.0-dev, commit 6ea86e84) on the M4 Max 48 GB, macOS 27.3.1; server and tunnel were stopped after the battery.
- **Model and load:** Preyazz IQ4_XS 33.32 GiB + mmproj-F16 0.84 GiB, SHA256 checked against the pack's SHA256SUMS.txt; loaded in 1.6 s (mmap), RSS ~27.3 GB on a 1k request (below the 37-40 GB estimate), context 131072, KV q8_0, PLE table on CPU (`-ot "per_layer_token_embd.weight=CPU"`).
- **Smoke:** /v1/models (multimodal), chat, tool call (weather Paris) and a 64x64 image (answered "Red") all passed; ~1,000 tok/s prefill and ~62 tok/s decode at ~1.2k prompt tokens.
- **MTP:** `--spec-type draft-mtp --spec-draft-n-max 2` gave 61.8 tok/s decode with 32% acceptance (364 drafted / 117 accepted) vs 62.2 tok/s without it; slower, so the baseline server was kept for the battery.
- **Pre-declared rule applied — candidate does NOT advance.** Passes: hard gates 12/13 (only `stability` fails on llama.cpp `/status`; all 12 functional gates of the 8k/32k screen pass), ToolCall-15 93/100 (>=83), briefing 12/12 (>=10), shuffle 6/6 with 0 hijacks (>=5/6), real tasks 2/3 (>=2/3; RT-01 and RT-03 pass, RT-05 fails), vision 5/5, no timeout or runaway reasoning. **Fails: local-agent-evals runner 66.7% (<80)** — tool calling 36/36 and bayesian math 5/5, but the self-healing track starved in both turns (2,048 eval tokens consumed by thinking, 0 code lines).
- **Real-tasks rerun:** the first pass failed all 3 trials with agent_exit 1 and 0 tokens because `agnes-31-flash` was not listed in `scratch/opencode-local.json` (OpenCode `provider.no-route`); the model entry was added and `--steps real-tasks,report` rerun. The failed log is kept in `scratch/screening/agnes-31-flash/real-tasks.failed-config.jsonl`. Valid rerun: RT-01 1/1 (110.3 s), RT-03 1/1 (93.6 s), RT-05 0/1 (105.7 s).
- **TTFT CSV metadata fix:** `bench_ttft.py` defaults `--draft` to `DFlash2`; `run_screening.py` now passes `--draft <value or none>` explicitly. The CSV `draft` field here was corrected to `none` (TTFT numbers unchanged).
- **Raw file map:** `screening-agnes-31-flash-{hard-gates,toolcall15,runner,briefing,shuffle,vision,state}.json`, `screening-agnes-31-flash-ttft.csv`, `screening-agnes-31-flash-real-tasks.jsonl`.
- **Exploratory follow-up (2026-12-31, outside the T29 verdict):** the runner 0/10 was thinking-budget starvation. With the server started with `--reasoning-budget 1024` and the standard runner (`--think true`, 2,048 cap) the runner scored **96.7% Unattended Ready** (self-healing 9/10 -> 9/10); `--reasoning off` + `--think false` gave 66.7% (9/10 -> 0/10, no starvation); a harness budget of 8,192 gave Turn 2 9, 10, 9 /10 over 3 trials. Full matrix: [runner-thinking-budget.md](runner-thinking-budget.md). The pre-declared verdict is unchanged until a full re-screen with amended flags.
