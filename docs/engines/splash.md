# Splash

Local inference engine for Apple Silicon by `incoai`: https://github.com/incoai/splash

## Why Splash for Muse Glimmer 1.5

- Fastest measured engine for Glimmer on Apple Silicon: prefill splits each FFN across the **Neural Engine**; DFlash2 draft accelerates decoding.
- On M4 Max 64 GB with Shiftedx Glimmer build (Splash 1.9.0 + DFlash2): **~95 tok/s** greedy avg, **532 tok/s** prefill, **21.5 s** first token on a 10.7k agent prompt (vs 66 tok/s / 251 tok/s / 43.3 s for oMLX 0.8.7 + DFlash2).
- Supports Glimmer 1.5 from **1.9.0**: 1M native context, images/video, LoRA, configurable thinking budget, DFlash2 draft auto-install.
- Persistent prefix cache and SSD KV cache.

## Requirements

- Apple M3 or newer (official build)
- **macOS 26.4 or newer**
- For M1/M2 there is a community fork `splash-m1` (paperniuk/splash); note its reported tool-calling issue with Glimmer MLX (issue #196).

## Install

- Desktop app: download `Splash.dmg` from GitHub Releases (requires M3+, macOS 26.4+), drag to Applications.
- CLI via Homebrew:

~~~bash
brew install incoai/tap/splash
# or app cask: brew install --cask splash-app (per release notes)
brew upgrade splash
~~~

## Run Glimmer

~~~bash
splash serve \
  --model Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX \
  --reasoning-effort low
~~~

- The first run downloads the model and its matching DFlash2 draft (`meta-models/Muse-Glimmer-1.5-30B-assistant`); later runs reuse both.
- Once it prints `Ready`, the web UI/API is at `http://127.0.0.1:8000`.
- Coding agents: `splash opencode` / `splash claude` / `splash codex` / `splash hermes` / `splash pi` (pass `--port` if the server used another port).
- Meta's official GGUF also works: `splash serve --model meta-models/Muse-Glimmer-1.5-30B-GGUF:INT4-Q4_K`.

## Recommended flags for our Mac

~~~bash
splash serve \
  --model Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX \
  --reasoning-effort low \
  --persistent-cache \
  --idle-release off \
  --max-memory 28G
~~~

| Flag | Purpose |
| --- | --- |
| `--persistent-cache` | Keep SSD prefix cache across restarts (`--cache-dir` optional; default `~/Library/Caches/Splash/prefix-cache`) |
| `--max-cache-disk` / `--max-cache-disk-writes` / `--cache-history-spacing` | Control SSD cache size, daily write budget, checkpoint spacing (default 8K, min 4K) |
| `--idle-release off` | Keep model loaded while idle (default releases after 10 min) |
| `--max-memory 28G` | Cap Metal memory use |
| `--language-only` | Skip vision tower and serve text only (saves memory/load if no images) |
| `--kv-format int8` (default), `bf16`, `q4_gs32_zpf16` | KV cache precision; 1.9.1 4-bit KV uses ~39% less memory per token on full-attention layers |
| `--max-context 100K` | Cap context if needed |
| `--max-concurrent-requests 16` | Default 4, max 64 |
| `--disable-ane` | **Avoid** for speed: prefill runs on GPU alone, losing Neural Engine acceleration |
| `--activations bf16` / `auto` | Glimmer default is `bf16`; `auto` is used by the experimental int8 prefill path below |

## Sampling and reasoning

- Splash uses Meta's sampling defaults (1.0 / 0.95 / 64) when a request sends none; it cannot override sampling sent by a client. Use `--sampling-default temperature=1.0` etc. if your client omits fields.
- `--reasoning-effort low` pins effort for every Chat/Responses/Messages request (or each request's own value). `none`/`off` disables thinking.
- Recommended starting point for Glimmer: `--reasoning-effort low` (tuned score 124-125/134 with ~11k quality tokens; `xhigh` costs 5x tokens for similar score).
- Per-request `enable_thinking: false` (local-agent-evals `--think false`) is not honored while the server pins `--reasoning-effort low`: Qwen4 still reasoned through the 2,048-token cap and returned no code (runner 66.7%). Use `--reasoning-effort none` to genuinely disable thinking, or cap it with `--thinking-token-budget N` (e.g. 1024 makes Qwen4 reach 100% on the runner with `--think true`). See `docs/benchmarks/results/runner-thinking-budget.md`.

## Caching and prompt reuse

- Exact-prefix caching is built in while the server runs; `--persistent-cache` keeps it across restarts/upgrades/crashes of the same model.
- An upgrade that changes the cache namespace (weight image size/format) starts the cache cold once; layout-only upgrades keep it.
- `docs/api.md`: chat requests also reuse tokenized history at literal message-end boundaries, including images.
- A 10.7k-token agent prompt cold-prefills in ~21.5 s on M4 Max 64 GB; warm/cached turns only process new tokens. Keep system prompt + tool definitions stable for cache hits.

## Performance notes and experimental flags

- **1.9.1** (2026-12-21): Glimmer decode up to 15% faster (optimized Q4_K kernels). On 48 GB M5 Pro 32-core with ANE enabled: 121 tok/s after 300-token prompt, 105 tok/s at 128K.
- **PR #1375 — int8 prefill for Glimmer 1.5**: with `SPLASH_GLIMMER_INT8_PREFILL=1` and `--activations auto`, cold TTFT drops **26-31%** for Q4_K checkpoints and 15-18% for other GGUF/NVFP4 files on M5-class GPUs (Apple10/Apple11; Apple9 never takes it) vs 1.9.1, measured on a 64-core M5 Ultra. Decode unchanged. Not yet confirmed on M4 Max — benchmark before adopting.
- Splash also supports `SPLASH_GLIMMER_INT8_LOSSY=0` to keep certain formats on bf16 (slower 8-16% on Q6_K/NVFP4, 1-3% on UD-Q3/Q2).
- Why it is fast: `docs/models.md` — Glimmer prefill splits each FFN with the Neural Engine, and its publisher GGUF + draft under INT8 KV and `--activations auto` has a decode cycle similar to Qwen3.8-27B.

## Caveats

- Tool calling: issue paperniuk/splash#196 reports Glimmer MLX on the `splash-m1` fork never emitting structured `tool_calls` (M1 Max, 1.9.1-m1), while same weights on oMLX 0.8.7 work. Test with our official Splash build; fall back to oMLX 0.8.9 if structured tool calls fail.
- Loading time: first Splash start on a 48 GB Mac mini took 79 s (one-off measuring step); later loads 16-21 s. Keep model loaded with `--idle-release off`.