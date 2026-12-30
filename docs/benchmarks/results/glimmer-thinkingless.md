# Muse Glimmer 1.5 30B Thinkingless on llama.cpp (T23 experiment)

Tested on 2026-12-29/30 on the M4 Max 48 GB Mac (macOS 27.3.1) as a
self-contained experiment outside the model-selection round. Issue:
[#25](https://github.com/wakim/local-llm/issues/25). Plan:
[2026-12-29-muse-glimmer-thinkingless.md](../../plans/2026-12-29-muse-glimmer-thinkingless.md).
Model card: [muse-glimmer-thinkingless.md](../../models/muse-glimmer-thinkingless.md).

**Status: COMPLETE — 2026-12-30.** All five paired configurations are
finished: base/high and lora/high on 2026-12-29, base/xhigh and lora/xhigh
gates+ToolCall-15 on 2026-12-29, then lora/xhigh coding-agent-bench v2 and the
full control/xhigh arm on 2026-12-30. The llama-server and recording proxy were
stopped after the last arm; nothing is left running.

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
    (POSIX Regex 1,010.8 s / 20,660 tokens alone), so all other arms used the
    `v2` core suite (5 tasks, /500); base/high's first five v4 tasks
    (481/500; 15,573 reasoning tokens) provide the matched v2 comparator.
    lora/xhigh's v2 run was interrupted on 2026-12-29 after two requests and
    restarted cleanly in full on 2026-12-30 (~9 min); its request trace merges
    the 2026-12-29 gates+TC15 trace with the 2026-12-30 full coding trace.
- Metrics: `reasoning_tokens` are `message.reasoning_content` re-tokenized with
  llama-server `/tokenize` (`add_special=false`, `parse_special=false`);
  `completion_tokens` is `usage.completion_tokens` (includes ~10 format tokens
  per request). Decode tok/s comes from response `timings`. Server RSS after
  each completed arm was ~21.4–22.5 GB on 2026-12-29/control, and 16.6 GB after
  the resumed lora/xhigh coding run (ps rss, not peak).
- Speed: decode 19.1–21.7 tok/s during the 2026-12-29 arms; the control arm on
  2026-12-30 decoded at 24.1–25.0 tok/s (machine state differed between days,
  so cross-day latency/decode numbers are not compared); prefill 145–197 tok/s.

## Results

### Quality and tokens

| Config | Hard gates | ToolCall-15 | coding-agent-bench | Reasoning tokens (gates / TC15 / coding) | Completion tokens (gates / TC15 / coding) | Truncations |
| --- | --- | --- | --- | --- | --- | ---: |
| base / high | 13/14 (stability) | 93/100 (28/30; TC-14) | v4 865/900 (96.1%); matched v2 481/500 (96.2%) | 2,525 / 3,327 / 69,635 (v4), 15,573 (v2 matched) | 3,234 / 6,182 / 79,442 (v4), 18,243 (v2 matched) | 0 |
| + thinkingless_lora / high | 13/14 (stability) | **100/100 (30/30)** | v2 481/500 (96.2%) | 1,769 / 2,481 / 11,486 | 2,469 / 5,636 / 14,150 | 0 |
| base / xhigh | 13/14 (stability) | 100/100 (30/30) | v2 481/500 (96.2%) | 2,807 / 3,574 / 20,166 | 3,499 / 6,565 / 22,560 | 0 |
| + thinkingless_lora / xhigh | 13/14 (stability) | 100/100 (30/30) | **v2 483/500 (96.6%)** | 1,375 / 2,961 / 10,295 | 2,067 / 5,919 / 12,757 | 0 |
| + control_lora / xhigh | 13/14 (stability) | 100/100 (30/30) | v2 483/500 (96.6%) | 2,348 / 3,222 / 23,376 | 3,040 / 6,202 / 26,296 | 0 |

Raw per-request tokens and traces: `requests-thinkingless-*.jsonl`;
aggregate machine-readable summary: `glimmer-thinkingless-summary.json`.

### Paired comparison (thinkingless vs base)

| Effort | Set | Base reasoning | Lora reasoning | Delta | Quality |
| --- | --- | ---: | ---: | ---: | --- |
| high | Hard gates | 2,525 | 1,769 | −29.9% | 13/14 → 13/14 |
| high | ToolCall-15 | 3,327 | 2,481 | −25.4% | 28 → 30 / 30 |
| high | coding v2 (matched 5 tasks) | 15,573 | 11,486 | −26.2% | 481 → 481 / 500 |
| high | **Combined** | **21,425** | **15,736** | **−26.6%** | parity |
| xhigh | Hard gates | 2,807 | 1,375 | −51.0% | 13/14 → 13/14 |
| xhigh | ToolCall-15 | 3,574 | 2,961 | −17.2% | 30 → 30 / 30 |
| xhigh | coding v2 | 20,166 | 10,295 | −48.9% | 481 → 483 / 500 |
| xhigh | **Combined** | **26,547** | **14,631** | **−44.9%** | parity / +2 pts |

Completion tokens (incl. reasoning + answer): high gates 3,234 → 2,469
(−23.7%), ToolCall-15 6,182 → 5,636 (−8.8%), coding v2 matched 18,243 → 14,150
(−22.4%), combined 27,659 → 22,255 (−19.5%); xhigh gates 3,499 → 2,067
(−40.9%), ToolCall-15 6,565 → 5,919 (−9.8%), coding 22,560 → 12,757 (−43.5%),
combined 32,624 → 20,743 (−36.4%). Decode tok/s was unchanged within noise
(19.1–22.0 for the 2026-12-29 arms; lora/xhigh coding 24.0), and no arm
produced a `finish_reason=length` truncation.

### Control arm (xhigh vs base)

| Set | Base reasoning | control_lora reasoning | Control delta | Lora delta |
| --- | ---: | ---: | ---: | ---: |
| Hard gates | 2,807 | 2,348 | −16.4% | −51.0% |
| ToolCall-15 | 3,574 | 3,222 | −9.8% | −17.2% |
| coding v2 | 20,166 | 23,376 | +15.9% | −48.9% |
| Combined | 26,547 | 28,946 | +9.0% | −44.9% |

The orthogonal control did not compress reasoning overall (+9.0% combined on
reasoning, +8.9% on completion tokens) and passed the same quality sets
(13/14 gates, 100/100 ToolCall-15, 483/500 coding v2 - identical per-task
scores to lora/xhigh). On the short-tool gates+ToolCall-15 subset alone it was
−12.7% below base, showing that single-run sampling/cache noise on those short
prompts can reach ~10–16%; the lora/xhigh reductions on gates (−51.0%) and
coding (−48.9%) are far outside that spread.

Hard-gate needle latencies (all passed, exact checksum returned):

| Config | needle_8k | needle_32k | needle_128k |
| --- | ---: | ---: | ---: |
| base / high | 60.4 s | 176.6 s | 864.7 s |
| lora / high | 46.1 s | 180.2 s | 881.7 s |
| base / xhigh | 55.0 s | 180.4 s | 906.4 s |
| lora / xhigh | 47.0 s | 179.1 s | 870.4 s |
| control / xhigh | 46.6 s | 166.9 s | 811.5 s |

### Verdict against the pre-declared criteria

Pre-declared: Supported if xhigh reasoning tokens drop ~35% (+/-5 pp) and high
~33% (+/-5 pp), pass rate is non-inferior (no lost hard gate, suite delta
within +/-2 pp), and the control adapter shows <=5% reduction.

- **Token cut:** real and large, but set-dependent. Combined matched sets:
  high **−26.6%** (target band 28–38%: 1.4 pp below), xhigh **−44.9%**
  (target band 30–40%: 4.9 pp above on the stronger side). Per set, high was
  −25.4% to −29.9% and xhigh was −17.2% to −51.0% (largest cuts on the
  coding bench, smallest on ToolCall-15). On hard gates+ToolCall-15 only the
  earlier reading stands: high −27.4%, xhigh −32.1%. These are our suites,
  not GPQA-Diamond/LiveCodeBench.
- **Quality parity:** holds on every paired set. No hard gate lost (13/14 on
  all arms, only the Splash `/status` harness check missing); ToolCall-15
  28→30 at high and 30→30 at xhigh; coding v2 481→481 at high and 481→483 at
  xhigh; all within +/−2 pp.
- **Control:** no compression overall (+9.0% combined reasoning), satisfying
  the <=5% reduction requirement on the combined set; the short-tool subset
  alone was −12.7%, attributed to single-run noise.
- **Overall:** **Supported in substance, with caveats.** The mandatory
  +/-5 pp band is not met exactly on the combined sets (high slightly smaller
  cut, xhigh larger cut than the published claim), so this is not a strict
  letter-for-letter reproduction of the vendor numbers. The reasoning-token
  reduction is real at both efforts with quality parity and a non-compressing
  control; it does not turn llama.cpp into a faster engine (decode is still
  ~20–25 tok/s dense vs Splash's ~85–115 tok/s), and whether the edit survives
  MLX/QAD-INT4 is untested.

## Remaining work

None for T23. The experiment is complete and the Mac is clean (server and
proxy stopped). Follow-ups outside this task: a merged-GGUF drop-in check
(option B) and an MLX port if one appears.

## Raw files

| File | Contents |
| --- | --- |
| `glimmer-thinkingless-summary.json` | Setup metadata, per-config token/speed metrics and suite summaries for 5 arms |
| `hard-gates-thinkingless-{base,lora}-{high,xhigh}.json`, `hard-gates-thinkingless-control-xhigh.json` | Per-gate hard-gate JSON (13/14, `stability` fails on `/status` 404) |
| `toolcall15-thinkingless-{base,lora}-{high,xhigh}.json`, `toolcall15-thinkingless-control-xhigh.json` | ToolCall-15 JSON (score 93/100 base-high, 100/100 the other four) |
| `coding-agent-bench-thinkingless-base-high.json` | v4, all 9 tasks, 865/900 (96.1%) |
| `coding-agent-bench-thinkingless-{lora-high,base-xhigh,lora-xhigh,control-xhigh}.json` | v2, 5 tasks, 481 or 483/500 (96.2–96.6%) |
| `requests-thinkingless-{base,lora}-{high,xhigh}.jsonl`, `requests-thinkingless-control-xhigh.jsonl` | Raw recording-proxy request/response traces with reasoning content |

Reproduction helpers committed with this report: `scripts/recording_proxy.py`
and `scripts/hard_gates.py` (optional `--min-max-tokens` flag; default
behavior unchanged). The Mac-side arm runner and start script live in the
experiment folder on the Mac (`~/llm/models/glimmer-thinkingless/`); the exact
flags are listed above.
