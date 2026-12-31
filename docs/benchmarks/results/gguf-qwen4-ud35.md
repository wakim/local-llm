# Qwen4-35B-A3B Unsloth Dynamic v3.5 (UD-Q3_K_XL) on llama.cpp (T21)

Tested on 2026-12-31 on the M4 Max 48 GB Mac (macOS 27.3.1) as an experiment
outside the model-selection round. Issue: [#22](https://github.com/wakim/local-llm/issues/22).
Plan: [2026-12-28-unsloth-ud35-qwen4.md](../../plans/2026-12-28-unsloth-ud35-qwen4.md).
Model card: [qwen4-35b-a3b.md](../../models/qwen4-35b-a3b.md).

**Status: COMPLETE — 2026-12-31.** One UD3.5 quant (UD-Q3_K_XL, 30.9 GB) was
downloaded and served on llama.cpp b13806; short-prompt TTFT/decode/memory,
hard gates, ToolCall-15 and one OpenCode real task (RT-03) were recorded. The
llama-server and SSH tunnel were stopped at the end. Not enough evidence to
replace the Splash T17 build: quality smoke was strong (TC15 100/100) but
speed is ~1.7–2.5x slower at prefill and ~2x at decode, with ~12 GB more RSS.

## Setup

- Engine: **llama.cpp b13806** (`1.2.0-dev`, build 13806, commit
  `333ab2e26`, official macOS arm64 prebuilt at `~/llm/bin/llama-b13806`);
  no sudo install needed.
- Weights: **`unsloth/Qwen4-35B-A3B-GGUF` UD-Q3_K_XL** (Unsloth Dynamic v3.5,
  released 2026-12-28), 2 shards:
  `Qwen4-35B-A3B-UD-Q3_K_XL-00001-of-00002.gguf` (19,360,743,520 B) +
  `-00002-of-00002.gguf` (11,520,258,240 B) = **30.88 GB** under
  `~/llm/models/qwen4-ud35/`. `mmproj-F16.gguf` (899 MB) was also downloaded
  but **not loaded** (text-only tests; no vision step in T21).
- Server flags (final, 196,608 context):
  `llama-server -m Qwen4-35B-A3B-UD-Q3_K_XL-00001-of-00002.gguf -a qwen4-ud35 --host 127.0.0.1 --port 8000 -c 196608 -ctk q8_0 -ctv q8_0 -fa on --jinja --reasoning-effort low --reasoning-format deepseek --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 --repeat-penalty 1.0 --presence-penalty 0.0 --seed 42 -np 1 --metrics`.
  - Qwen4 recommended thinking sampling (temp 1.0, top_p 0.95, top_k 20,
    min_p 0.0); `--reasoning-effort low` matches the T17 Splash baseline
    (Qwen4 default is high); thinking on by default in the template.
  - llama.cpp log warnings/notes: `blk.40` tensors unused/ignored (the MTP
    layer is not used here, no speculative decoding), `Flash Attention over
    K/V rows not supported, set to disabled` (on this Metal build), chat
    template preserves reasoning by default.
- Context: started at `-c 131072`, which rejected `needle_128k` (the harness
  prompt is 142,540 tokens with this tokenizer/template); restarted at
  `-c 196608` so needle 128k fits. TTFT CSV flags reflect the 196,608 server.
- Memory: no `/status` (llama.cpp returns 404; the `stability` gate fails as
  on oMLX/Strata); peak memory taken from `ps -o rss` of llama-server:
  **33.4 GB** after hard gates/TC15/RT-03 (24.9 GB right after hard gates,
  21.3 GB after the first 1k request). Splash T17 Qwen4 peak was 21.5–21.8 GB.

## Results

### TTFT / decode — 1k chat (3 runs, same server)

Raw: [ttft-qwen4-ud35.csv](ttft-qwen4-ud35.csv). `bench_ttft.py --kind chat --target-tokens 1230 --runs 3`:

| Run | Prompt tokens | TTFT | Decode tok/s |
| --- | ---: | ---: | ---: |
| cold-1 (fresh server load, -c 131072) | 1,121 | **1.681 s** | 71.9 |
| cold-1 (same server after hard gates, -c 196608) | 1,121 | **1.127 s** | 72.0 |
| cold-2 (prefix hit) | 1,121 | 0.079 s | 73.2 |
| cold-3 (prefix hit) | 1,121 | 0.096 s | 72.2 |
| Splash 1.9.1 T17 baseline | 1,121 | 0.681 s | 145–187 |

- Cold prefill: **1.681 s fresh-load** (667 tok/s) or **1.127 s after warm-up**
  (995 tok/s) vs Splash 0.681 s (1,646 tok/s) — ~2.5x / ~1.7x slower.
- Cached TTFT (0.079–0.096 s) matches/beats Splash (0.098–0.099 s).
- Decode **72–73 tok/s** vs Splash 145–187 tok/s (~2.0–2.6x slower).
- Peak RSS 33.4 GB vs Splash 21.5 GB.

### Hard gates — 13/14 (functional ceiling)

Raw: [hard-gates-qwen4-ud35.json](hard-gates-qwen4-ud35.json). First pass at
`-c 131072` was 12/14: all 11 functional gates except `needle_128k` passed;
that gate failed with HTTP 400 (prompt 142,540 tokens > context 131,072).
Server restarted at `-c 196608`:

- Passed 13/14: `openai_compat`, `tool_calls_auto`, `tool_calls_required`,
  `tool_restraint`, `tool_result_loop`, `multi_step_chained`,
  `parallel_calls`, `format_exact_json`, `format_exact_enum`,
  `format_short_answer`, `needle_8k` (8.4 s), `needle_32k` (36.3 s),
  `needle_128k` (206.3 s).
- Failed only `stability`: harness reads Splash `/status` (llama.cpp 404);
  same harness limitation as T22/T23. **13/13 functional gates passed.**

### ToolCall-15 — 100/100

Raw: [toolcall15-qwen4-ud35.json](toolcall15-qwen4-ud35.json)
(`--temperature 0 --model llamacpp:qwen4-ud35`, `LLM_MODELS` env override).

- **30/30 points, 15/15 scenarios pass, finalScore 100** (all categories A–E
  6/6). Splash Qwen4 T17 baseline: 93/100 (28/30, TC-03 failed).
- TC-09 parallel calls were issued in the same assistant turn; TC-12 refused
  cleanly without a delete tool; TC-13 recovered from empty search results.

### OpenCode real task — RT-03 1/1 PASS

One task through the tunnel with `scripts/run_real_tasks.py --model qwen4-ud35
--tasks RT-03 --trials 1 --timeout 900` (raw:
[real-tasks-qwen4-ud35.jsonl](real-tasks-qwen4-ud35.jsonl)):

- **RT-03 Order total pricing bugfix: pass** in 83.9 s, 20,360 input tokens
  (+128,884 cache-read), 3,290 output tokens, changed `src/orders.py`; all 4
  hidden tests OK.
- T17 Splash Qwen4 RT-03 was 3/3, median 45.8 s. RT-01/02/04/05/06 were not
  run in T21 (plan asked for one real task only).

## Verdict and scope

- The Unsloth Dynamic v3.5 **UD-Q3_K_XL** GGUF works on the Mac through
  llama.cpp b13806: 13/13 functional gates, **ToolCall-15 100/100**, RT-03
  pass. Quality smoke is at least equal to the Splash Qwen4 build.
- Speed is worse on this M4 Max: cold TTFT 1.681 s fresh (1.127 s after
  warm-up) vs 0.681 s, decode 72–73 vs 145–187 tok/s, RSS 33.4 GB vs 21.5 GB.
  **No basis to replace the Splash Qwen4 MLX 4-bit build**, which keeps the
  T17 numbers; the UD3.5 GGUF is a working llama.cpp fallback/experiment.
- Not run (out of T21 scope): coding-agent-bench, local-agent-evals, vision
  (mmproj downloaded but not loaded), the other 5 real tasks, and long-context
  TTFT beyond the 128k needle gate.
- Server and SSH tunnel stopped; the 30.9 GB GGUF stays at
  `~/llm/models/qwen4-ud35/`. T21 closed with this result.
