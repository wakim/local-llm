# Optimizing TTFT (initial response time)

Baseline from published measurements: on M4 Max 64 GB, Splash 1.9.0 + DFlash2 with Glimmer reads a 10.7k-token agent prompt at **532 tok/s prefill**, so first token takes **~21.5 s**. Our target is to reduce the cold number where possible and make daily turns hit cache.

## Understand the cost

`TTFT ≈ prompt_tokens / prefill_tok_s + fixed_overhead`

- The ~20 s is **cold prefill** of the initial prompt (system prompt + tool definitions + history).
- **DFlash/draft models do not speed up prefill** — they speed up decode after the first token.
- **Reasoning effort** does not change TTFT much; `low` reduces total tokens/time after the first token.
- Cache hits skip prefill of the unchanged prefix; only new tokens cost.

## Lever 1 — prefix cache and prewarming (biggest for repeated use)

1. Run Splash with `--persistent-cache` and `--idle-release off`. In-run exact-prefix caching is already on; persistent cache survives restarts/upgrades (a namespace change can cold-start once).
2. **Pre-warm at server start:** send one short request that has the **same system prompt and tools** as your agent. This pays the cold prefill once at boot; the first real message hits the prefix cache.
3. Keep system prompt, tool definitions, and model/settings stable within a session; editing old messages, changing tools/skills/MCP servers, switching model, or restarting without persistent cache invalidates the prefix.
4. Splash `docs/api.md`: chat requests reuse tokenized history at message boundaries; check `--cache-history-spacing` (default 8K, min 4K) if you edit history often.

**Expected:** cold first request ~21.5 s; warm subsequent turns only process new tokens (seconds depending on added text).

## Lever 2 — shrink the initial prompt (linear, predictable)

At 532 tok/s, **each 1,000 tokens ≈ 1.9 s**:

| Initial prompt | Estimated cold prefill |
| ---: | ---: |
| 10.7k (current baseline) | ~20 s |
| 6k | ~11 s |
| 4k | ~7.5 s |

Actions:

- Disable MCP servers, skills, plugins, and tool schemas not needed for the task. Tool definitions usually dominate agent prompts.
- Trim `AGENTS.md` / system instructions; keep only task-relevant rules.
- Do not attach large files in the first turn; let the agent read files on demand or use retrieval.
- For plain chat/quick questions, use a short prompt or start an interactive session without agent tools.
- Use `--language-only` if vision is not needed (less memory/load, text path only).
- If using OpenCode/Claude Code, inspect token usage (`/context` or provider usage fields) and aim for a lean prompt; keep sessions below ~100k for speed, and new session per task.

## Lever 3 — engine tuning for prefill

- Use **Splash 1.9.1+** (decode +15% on Glimmer; keep ANE enabled).
- Test the experimental **Splash INT8 prefill**: `SPLASH_GLIMMER_INT8_PREFILL=1` and `--activations auto`. Published on M5-class GPUs: cold TTFT -26-31% for Q4_K checkpoints and -15-18% for others on M5 Ultra; **not confirmed on M4 Max** — measure and keep only if faster and output quality is unchanged.
- Benchmark **oMLX 0.8.9 with `a8_prefill_enabled`**: prefill +34-54% on M5 Max for Glimmer QAD checkpoints (decode unchanged in that PR); 0.8.9 also improves Glimmer decode. Measure on M4 Max; if prefill beats Splash and tool calls work, consider oMLX for prefill-heavy agent sessions.
- oMLX Prefill Accelerator V2 (helper machine) is not available with our 6 GB RTX 4050 Laptop; it needs a 10 GB+ NVIDIA GPU or a second Mac.
- Avoid `--disable-ane`; choose `--kv-format int8` (default) for speed/memory balance; 4-bit KV saves memory at long context, not cold TTFT for short prompts.

## Lever 4 — hardware and OS hygiene

- AC power, High Power mode, closed heavy apps; thermal throttling or memory/swap pressure hurts prefill badly.
- Keep the server running (`--idle-release off`); model load takes seconds (first Splash start can take ~79 s).
- Free disk space for cache/model; ensure nothing else is using the GPU heavily.
- Memory cap `--max-memory 28G` (or default ~36 GB limit) — don't force swap.

## Lever 5 — route by task

- Use **Qwen4-35B-A3B** for quick answers and very long contexts: community prefill ~1,400 tok/s (10k prompt in ~7 s) vs Glimmer's 532 tok/s. Glimmer compensates on hard coding tasks by needing ~3x fewer tokens per task (66k vs 205k published), so total task time may still favor Glimmer.
- Keep Glimmer for code up to ~64k context per day-to-day use; above ~64k prompt reading becomes slow. Measured on this M4 Max (Splash 1.9.1, int8 KV): cold TTFT 22.2 s at 10k, 163.5 s at 64k, 464.1 s at 128k and ~39.4 min at 400k; prefill falls from 468 to 169 tok/s and decode from ~107 to ~49 tok/s, while warm cache hits stay ~0.5 s at every size. oMLX is slower (~200-250 tok/s prefill).
- `--reasoning-effort low` for daily use; `high`/`xhigh` only for long-horizon agent tasks.

## What to measure after SSH setup

1. Cold TTFT (fresh server, 10k agent prompt) with current config.
2. Warm TTFT (2nd/3rd turn, same prefix).
3. Warm TTFT after restart with `--persistent-cache`.
4. TTFT with lean prompt (4-6k tokens).
5. Splash experimental INT8 prefill vs default (if build supports the env flag).
6. oMLX 0.8.9 `a8_prefill_enabled` vs Splash on the same prompt.
7. Verify tool_calls and response quality on every config before keeping it.

Save results under `docs/benchmarks/results/` using the method in [benchmarks.md](benchmarks.md).