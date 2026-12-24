# Benchmark method (own measurements)

## TTFT measurement protocol

1. Use a fixed prompt set: a short chat (~1k tokens), a 10.7k-token agent prompt (system prompt + tool schemas), and optionally 32k/128k/400k prompts. For prompts above ~128k pass `--timeout 5400` to `scripts/bench_ttft.py`: the 400k prefill alone takes ~39 min.
2. For each config record:
   - Engine + version, model repo/revision, quantization, draft model, flags (`--persistent-cache`, `--reasoning-effort`, KV format, `a8_prefill_enabled`, `SPLASH_GLIMMER_INT8_PREFILL`).
   - Cold run: fresh server/model load, use `stream=true` and time until the first content/reasoning delta.
   - Warm run: repeat same request (cache hit), then a follow-up message.
   - Restart run with persistent cache enabled.
   - Prompt tokens, first-token latency, decode tok/s, peak memory.
3. Mac on AC power, High Power mode, no heavy background apps; one request at a time.
4. Repeat each measurement 3 times and record all runs; note outliers.

Useful tools on the PC: `curl.exe -w` for timing; or a small Python script in `scripts/` (to be added) that reads `/v1/chat/completions` streaming `usage` and time to first delta.

## Tool-calling validation

Send an OpenAI chat completion with a `tools` array (e.g., `get_weather(city)`) and verify the response contains a structured `tool_calls` object with valid JSON arguments, not just prose. Test with both `tool_choice: "auto"` and `"required"`. Record engine/version/model result in `docs/benchmarks/results/agent-tool-calls.md`.

## Model comparison plan

From the research session:

| Benchmark | What | Effort | Keep? |
| --- | --- | --- | --- |
| ToolCall-15 | Basic tool calling | Low | Screening |
| Terminal-Bench-Local Core-19 | Code + terminal pass/fail tasks | ~10h per model or more | Out of scope this round |
| Own 5-10 real tasks | Real repo tasks with tests | Medium | Most important |
| HARD-3 | Consistency on 3 repeated tasks | Low | Tie-breaker |
| Aider Polyglot | Multi-language edits | Medium (225 tasks) | Optional (2024 data) |
| BFCL v4 | Function calling | Medium | Optional (~20% eval error audit) |
| tau2-bench | Tools in user conversation | High | Skip (needs user-simulator model) |

Current scoring and tool choices are in [model-validation.md](model-validation.md): hard gates first, then **50% own tasks solved + 30% deterministic suites + 20% time per solved task**. With 20 tasks, 1-2 points difference is a tie -> pick the faster one. Same agent, 128k context, same time limit, recommended temperature per model, reasoning `high` for all models while comparing. **All tests and benchmarks run on the Mac, never on the Windows PC**; the PC is only the SSH control plane. Serve one model at a time locally on the Mac.

## Record format

Create a CSV in `docs/benchmarks/results/` with columns:

`date,engine,engine_version,model,quant,draft,flags,prompt_tokens,run_kind,cold_warm,ttft_s,decode_tok_s,peak_mem_gb,notes`