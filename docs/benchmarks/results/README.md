# Local measurement results

This folder stores our own measurements on the M4 Max 48 GB MacBook.

Nothing has been measured yet — SSH access and installation are pending.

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