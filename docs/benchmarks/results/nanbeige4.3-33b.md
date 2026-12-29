# Nanbeige4.3-33B on oMLX (T22 experiment)

Tested on 2026-12-29 on the M4 Max 48 GB Mac (macOS 27.3.1) as an OpenCode
backend candidate outside the model-selection round. Issue:
[#24](https://github.com/wakim/local-llm/issues/24). Model card:
[nanbeige4.3-33b.md](../../models/nanbeige4.3-33b.md).

## Setup

- Build: `pyros-vault/Nanbeige4.3-33B-oQ4e` (oMLX oQ 4-bit, Apache 2.0,
  19.48 GB download / 18.6 GB loaded), text-only, 33.1B dense.
- Engine: oMLX 0.8.9, `OMLX_BASE_PATH=~/llm/omlx-t22`, `omlx serve
  --model-dir ~/llm/omlx-t22/models --host 127.0.0.1 --port 8000 --headless`.
- Server defaults: temperature 1.0, top_p 0.95, max_tokens 32,768. Thinking is
  on by default; the template has no reasoning-effort control, so this is the
  closest equivalent to `--reasoning-effort low` (same as Cascade-3 in T18).
- Memory guard: balanced, ceiling 36.8 GB; Metal cap 37.4 GB (no sudo).
- Splash cannot serve this model (incoai/splash#595), so it is not comparable
  to the Splash runs on engine speed.

## Speed and memory

Raw: [ttft-nanbeige.csv](ttft-nanbeige.csv). Measured from the PC through the
SSH tunnel with `scripts/bench_ttft.py`; model loaded before the cold run.

| Prompt | Prompt tokens | Cold TTFT | Warm TTFT | Decode tok/s | Peak memory |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short chat | 942 | 4.61 s | 1.12 s | 24.2 | not measured |
| Agent | 8,733 | 52.1 s | 0.65 s | 21.6 | not measured |

- Cold prefill is ~167-204 tok/s; the dense 33B decodes at ~21-24 tok/s,
  roughly 4-5x slower than Glimmer (85-115) and Inkling (115-168) on Splash.
- oMLX reported the model loaded in 2.24 s at 18.60 GB; idle process RSS after
  load was 16.8 GB.
- Observed peak during the real task: **36.5 GB** at a ~38k-token prompt, when
  oMLX logged `Memory pressure level: ok -> hard` (soft 34.4, hard 36.3,
  ceiling 38.2 GB) and reclaimed the prefix cache. Long context above ~40k is
  not practical on 48 GB; 128k was not attempted.

## Hard gates

Raw: [hard-gates-nanbeige.json](hard-gates-nanbeige.json). Run at temperature
0 with `--needle-sizes 8000,32000 --timeout 1800` (128k dropped; KV cache is
~213 KB/token, ~27 GB at 128k).

| Result | Notes |
| --- | --- |
| **12/13** | Only `stability` failed, because it reads Splash's `/status` and oMLX returns HTTP 404 (same harness limit as Cascade-3). All tool-call, format and both needle gates passed. |

The first run was interrupted when the SSH tunnel hit its 600 s timeout during
`needle_32k`; the gates were rerun with a stable tunnel and those are the
recorded results. The rerun was warm (prefix cache), so its latencies are not
cold numbers; pass/fail is unaffected.

## ToolCall-15

Raw: [toolcall15-nanbeige.json](toolcall15-nanbeige.json). Temperature 0 on
the Mac, 371 s.

**100/100 (30/30, 5 stars)** - all 15 scenarios passed, including multi-step
chains, retry recovery, restraint and parallel calls. For reference on the
same suite: Glimmer 93, Inkling 93, Qwen4 93, Cascade-3 70.

## Own real task

Raw: [real-tasks-nanbeige.jsonl](real-tasks-nanbeige.jsonl). One task (RT-01),
one trial, 900 s limit, through OpenCode on the PC over the tunnel.

| Task | Result | Time | Tokens (in / cache read / out / reasoning) |
| --- | --- | ---: | --- |
| RT-01 | **failed, timed out**; 2 of 4 hidden tests passed | 900.2 s (timeout) | 29,234 / 137,216 / 3,425 / 4,051 over 76 requests |

The partial edit to `src/cache.py` passed `test_clear_and_refresh` and
`test_lru_eviction`; `test_basic` (delete returned None) and `test_ttl`
failed. The trial reached ~38k prompt tokens and hit oMLX hard memory pressure
twice, and the 900 s cap ended it before completion. (A first attempt was
discarded: the model was missing from `scratch/opencode-local.json`, so
OpenCode exited without calling the model.)

## Conclusion

Strong tool calling (100/100) and clean gates, but as a dense 33B on oMLX it
decodes at ~21-24 tok/s, is ~4-5x slower than the Splash roster models, and
the one real coding task timed out at 900 s with partial work and memory
pressure at ~38k context. Not a replacement for Glimmer or Qwen4; no further
tests were run.

## Comparison with the roster

Official composite scores are not computed yet (T19 / #20 is blocked on T17;
Nanbeige did not run every suite and is outside the round). Raw results:

| Test | Muse Glimmer 1.5 | Inkling 2 Mini | Qwen4-35B-A3B | Nemotron Cascade-3 | Nanbeige4.3-33B |
| --- | --- | --- | --- | --- | --- |
| Hard gates | 14/14 | 14/14 | 14/14 | 13/14 (oMLX `/status`) | 12/13 (oMLX `/status`; 128k not run) |
| ToolCall-15 | 93/100 | 93/100 | 93/100 | 70/100 | **100/100** |
| coding-agent-bench v4 | 88.3% | 77.1% | 61.1% / 67.4% (2 of 3) | 59.9% | not run |
| local-agent-evals runner | 93.3% | 91.5% | not run | 73.7% | not run |
| briefing / shuffle | 12/12 / 6/6 | 12/12 / 6/6 | not run | 6/12 / 0/6 | not run |
| Own real tasks | 15/18 (83.3%) | 11/18 (61.1%) | not run | stopped | RT-01, 1 trial: failed (timeout 900 s) |
| Decode tok/s (agent ~10k) | 104-108 | 115-145 | not run | not run | 21.6 |
| Cold TTFT agent ~10k | 22.2 s | 8.9 s | not run | not run | 52.1 s |

Nanbeige leads ToolCall-15 by 7 points over Glimmer, Inkling and Qwen4 and 30
over Cascade-3, but trails them heavily in speed and failed its only real task.
Full roster context: [model-selection.md](model-selection.md#cross-model-comparison-2026-12-29).
