# Muse Glimmer 1.5 30B Thinkingless on llama.cpp (T23 experiment)

Tested on 2026-12-29 on the M4 Max 48 GB Mac (macOS 27.3.1) as a
self-contained experiment outside the model-selection round. Issue:
[#25](https://github.com/wakim/local-llm/issues/25). Plan:
[2026-12-29-muse-glimmer-thinkingless.md](../../plans/2026-12-29-muse-glimmer-thinkingless.md).
Model card: [muse-glimmer-thinkingless.md](../../models/muse-glimmer-thinkingless.md).

**Status: PARTIAL — paused at the user's request at ~23:07 on 2026-12-29.**
Three of five planned paired configurations are complete, lora/xhigh finished
hard gates and ToolCall-15 but its coding-agent-bench run was interrupted, and
control/xhigh was not run. The llama-server and recording proxy were stopped and
the Mac was shut down. Nothing is left running.

## Setup

- Base weights: `unsloth/Muse-Glimmer-1.5-30B-GGUF` revision
  `3fd47b689ebdc2e160b537717cae869a85e1811a`, file
  `Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf` (15,686,273,120 bytes, sha256
  `638bff03d01a73b9a6efb869f8044e629f42664e947d1fc41956cdc192d584fa`).
  Unsloth and meta-models list no plain Q4_K_M base for this model; UD-Q4_K_XL
  is the closest available Q4_K_M-class file (15.69 GB) and was used for every arm.
- Adapters: `Ash-Eriga/Muse-Glimmer-1.5-30B-Thinkingless-GGUF` revision
  `93d5594a93cd716aa70d5c0f8b9ae901c3b9fb3c`:
  - `adapters/thinkingless_lora.gguf` — 474,912 bytes, sha256
    `8f81671666696cd12a9bd824b2fb6c27560f514ea48788b013195f5e0dd4fe16`
  - `adapters/thinkingless_control.gguf` — 474,912 bytes, sha256
    `d6730bef0cfcaff44ec802d72f34009a740481dc92a3c24a026b7a8a1d93e884`
    (downloaded and hash-checked, never served)
- Engine: llama.cpp `b13806` (`1.2.0-dev`, build 13806, commit `333ab2e26`),
  official macOS arm64 prebuilt, installed under `~/llm/bin` without sudo.
  No MLX build exists for Thinkingless, so Splash cannot serve it.
- Server flags (one arm at a time, 127.0.0.1:8000):
  `-m base-ud-q4_k_xl.gguf [--lora <adapter>] --alias glimmer-<arm>
  --host 127.0.0.1 --port 8000 -c 131072 --cache-type-k q8_0 --cache-type-v q8_0
  -fa on --jinja --reasoning-effort <high|xhigh> --reasoning-format deepseek
  --temp 0.6 --top-p 0.95 --seed 42 --parallel 1 --metrics`.
  llama-server defaults `top_k 64` and `min_p 0.05` remained in effect.
- Recording proxy: `scripts/recording_proxy.py` on 127.0.0.1:8010 forwarded
  to llama-server and logged every request/response; it injected
  `max_tokens=65536` when a suite omitted the field (the claim's cap).
- Sets at claim sampling (temperature 0.6, top_p 0.95, seed 42):
  - Hard gates: `scripts/hard_gates.py --temperature 0.6 --min-max-tokens 16384
    --needle-sizes 8000,32000,128000`. The new optional `--min-max-tokens` floor
    lifts the original 512–2048 caps so xhigh thinking is not truncated by the
    harness. `stability` still reads Splash's `/status`, which llama.cpp answers
    with HTTP 404, so that one gate fails identically on every arm (same harness
    limit as the Nanbeige T22 run).
  - ToolCall-15: `--temperature 0.6 --top-p 0.95 --timeout 1800`.
  - coding-agent-bench: `--temperature 0.6 --timeout 3600`. `v4` (9 tasks)
    was run on base/high. A single v4 run took ~54 min on this dense 30B
    (POSIX Regex 1,010.8 s / 20,660 tokens alone), so the remaining paired arms
    used the `v2` core suite (5 tasks, /500); base/high's first five v4 tasks
    (481/500) provide the matched v2 comparator.
- Metrics: `reasoning_tokens` are `message.reasoning_content` re-tokenized with
  llama-server `/tokenize` (`add_special=false`, `parse_special=false`);
  `completion_tokens` is `usage.completion_tokens` (includes ~10 format tokens
  per request). Decode tok/s comes from response `timings`. Server RSS after
  each completed arm was ~21.9–22.5 GB (`ps rss`), not peak.
- Speed: decode 20.5–21.7 tok/s during suite runs; prefill 145–197 tok/s.

## Results

### Quality and tokens

| Config | Hard gates | ToolCall-15 | coding-agent-bench | Reasoning tokens (gates / TC15 / coding) | Completion tokens (gates / TC15 / coding) | Truncations |
| --- | --- | --- | --- | --- | --- | ---: |
| base / high | 13/14 (stability) | 93/100 (28/30; TC-14) | v4 865/900 (96.1%); v2 subset 481/500 (96.2%) | 2,525 / 3,327 / 69,635 | 3,234 / 6,182 / 79,442 | 0 |
| + thinkingless_lora / high | 13/14 (stability) | **100/100 (30/30)** | v2 481/500 (96.2%) | 1,769 / 2,481 / 11,486 | 2,469 / 5,636 / 14,150 | 0 |
| base / xhigh | 13/14 (stability) | 100/100 (30/30) | v2 481/500 (96.2%) | 2,807 / 3,574 / 20,166 | 3,499 / 6,565 / 22,560 | 0 |
| + thinkingless_lora / xhigh | 13/14 (stability) | 100/100 (30/30) | **interrupted** (task 1: 97/100; task 2 generated, not scored) | 1,375 / 2,961 / 6,349* | 2,067 / 5,919 / 6,864* | 0 |
| + control_lora / xhigh | not run | not run | not run | — | — | — |

* coding numbers for lora/xhigh cover only the first two requests (2 of 5)
before the run was stopped; they are not a scored suite result.

Raw per-request tokens and traces: `requests-thinkingless-*.jsonl`; aggregate
machine-readable summary: `glimmer-thinkingless-summary.json`.

### Paired comparison (completed arms)

| Effort | Pair | Hard gates reasoning | ToolCall-15 reasoning | Combined gates+TC15 reasoning | Quality |
| --- | --- | ---: | ---: | ---: | --- |
| high | base → lora | 2,525 → 1,769 (**−29.9%**) | 3,327 → 2,481 (**−25.4%**) | 5,852 → 4,250 (**−27.4%**) | gates 13/14 → 13/14; TC15 28→30; coding v2 481→481/500 |
| xhigh | base → lora | 2,807 → 1,375 (**−51.0%**) | 3,574 → 2,961 (**−17.2%**) | 6,381 → 4,336 (**−32.1%**) | gates 13/14 → 13/14; TC15 30→30; coding base 481/500, lora interrupted |

Completion tokens (incl. reasoning + answer): high gates 3,234 → 2,469
(−23.7%), ToolCall-15 6,182 → 5,636 (−8.8%); xhigh gates 3,499 → 2,067
(−40.9%), ToolCall-15 6,565 → 5,919 (−9.8%). Decode tok/s was unchanged within
noise (19.1–21.7), and no arm produced a `finish_reason=length` truncation.

Hard-gate needle latencies (all passed, exact checksum returned):

| Config | needle_8k | needle_32k | needle_128k |
| --- | ---: | ---: | ---: |
| base / high | 60.4 s | 176.6 s | 864.7 s |
| lora / high | 46.1 s | 180.2 s | 881.7 s |
| base / xhigh | 55.0 s | 180.4 s | 906.4 s |
| lora / xhigh | 47.0 s | 179.1 s | 870.4 s |

### Verdict against the pre-declared criteria

A full **Supported** verdict is not available because the control arm is
missing and the lora/xhigh coding bench is incomplete. On the data recorded:

- **Token cut:** directionally consistent. high measured **−27.4%** on the
  combined hard-gates+ToolCall-15 prompts (criterion −33% ±5 pp, i.e. −28% to
  −38%: 0.6 pp outside the band on this prompt set); xhigh measured **−32.1%**
  (criterion −35% ±5 pp: inside the band). These are short-tool prompts, not
  GPQA-Diamond/LiveCodeBench, and each arm is one run with 53–56 calls.
- **Quality parity:** holds on every completed paired set. Same hard gates
  (13/14, only the Splash `/status` harness check missing), ToolCall-15 28→30
  at high and 30→30 at xhigh, and coding-agent-bench v2 481/500 both arms at
  high (identical per-task scores); base/xhigh also 481/500. lora/xhigh
  scored task 1 97/100 before interruption.
- **Control:** no control data, so the claim that the orthogonal adapter does
  not compress reasoning is untested here.
- **Overall:** **Partial / inconclusive** — the reasoning-token reduction is
  real on the completed arms at both efforts with no observed quality or speed
  regression, but the test is not finished.

## Remaining work

1. `run-arm.sh control xhigh` (~40 min: hard gates with 128k needle ~21 min,
   ToolCall-15 ~5 min, coding bench v2 ~15 min).
2. lora/xhigh coding-agent-bench v2 (~15 min; task 1/5 partial log kept).
3. Aggregate all five arms and update this report with the control comparison.

## Raw files

| File | Contents |
| --- | --- |
| `glimmer-thinkingless-summary.json` | Setup metadata, per-config token/speed metrics and suite summaries |
| `hard-gates-thinkingless-{base,lora}-{high,xhigh}.json` | Per-gate hard-gate JSON (13/14, `stability` fails on `/status` 404) |
| `toolcall15-thinkingless-{base,lora}-{high,xhigh}.json` | ToolCall-15 JSON (score 93/100 base-high, 100/100 the other three) |
| `coding-agent-bench-thinkingless-base-high.json` | v4, all 9 tasks, 865/900 (96.1%) |
| `coding-agent-bench-thinkingless-{lora-high,base-xhigh}.json` | v2, 5 tasks, 481/500 each (96.2%) |
| `requests-thinkingless-{base,lora}-{high,xhigh}.jsonl` | Raw recording-proxy request/response traces with reasoning content |

Reproduction helpers committed with this report: `scripts/recording_proxy.py`
(new) and `scripts/hard_gates.py` (optional `--min-max-tokens` flag; default
behavior unchanged). The Mac-side arm runner and start script live in the
experiment folder on the Mac (`~/llm/models/glimmer-thinkingless/`); the exact
flags are listed above.
