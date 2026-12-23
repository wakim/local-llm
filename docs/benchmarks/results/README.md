# Local measurement results

This folder stores our own measurements on the M4 Max 48 GB MacBook.

Measured on 2026-12-23 (macOS 26.7.2, Splash 1.9.1, Muse Glimmer 1.5 MLX 4-bit QAD, DFlash2 draft, flags `--reasoning-effort low --persistent-cache --idle-release off --max-memory 28G`, measured from the Windows PC through the SSH tunnel with `scripts/bench_ttft.py`):

| Prompt | Prompt tokens | Cold TTFT | Warm TTFT | Decode tok/s | Peak memory |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short chat | 1,133 | 2.5 s | 0.19–0.24 s | 65–72 | 20.5 GB |
| Agent | 4,749 | 11.8 s | 0.23 s | 85–115 | 21.0 GB |
| Agent | 10,389 | 22.2 s | 0.24 s | 107–115 | 20.5 GB |
| Agent | 29,259 | 66.7 s | 0.24 s | 91–99 | 20.9 GB |

After a restart with the persistent cache kept, the 10.4k agent prompt produced its first token in 0.29–0.44 s instead of 22.2 s. Warm runs are complete prefix-cache hits, so they skip prefill almost entirely.

oMLX 0.8.9 comparison (same prompt, `a8_prefill_enabled` on, DFlash2 block 8; `ttft-omlx.csv`): 51.5 s cold TTFT (10,466 tokens, ~203 tok/s prefill), 0.33–0.54 s warm, 58–85 tok/s decode. Splash is 2.3x faster at cold prefill and ~1.4x at decode on this Mac.

## Planned result files

| File | What it records |
| --- | --- |
| `ttft-splash.csv` | Cold/warm TTFT, prompt tokens, prefill tok/s, decode tok/s, context size, engine flags, date |
| `ttft-omlx.csv` | Same for oMLX (with/without `a8_prefill_enabled`, DFlash on/off) |
| `agent-tool-calls.md` | Tool-calling validation notes per engine |
| `real-tasks.md` | 5-10 real coding tasks with pass/fail and time |

## Measurement checklist

- Record exact macOS version, engine version, model repo + revision, quantization, draft model, context length, KV cache format.
- Note whether the prompt is the first cold request, a cached second turn, or after a server restart.
- Keep Mac on AC power, High Power mode, no other heavy apps.
- For each run log: prompt tokens, time to first token, generation tokens/s, peak memory (`ps`/engine dashboard).