# Magnitude

Inference engine by magnitudedev (<https://github.com/magnitudedev/magnitude>, Apache 2.0;
<https://magnitude.dev>). It serves local GGUF models, including its own
Magnitude Elastic `EQ1`-`EQ8` tensor format, and exposes OpenAI- and
Anthropic-compatible APIs. Tested here with **Magnitude 0.3.59** (released
2026-12-29) on macOS 27.3.1 / M4 Max 48 GB for Muse Glimmer 1.5 30B EQ4
(T25, 2026-12-30).

## Install and run (CLI only, no sudo)

```bash
curl -fsSL https://magnitude.dev/install.sh | sh
~/.magnitude/bin/magnitude --version      # 0.3.59
nohup ~/.magnitude/bin/magnitude serve </dev/null > ~/llm/magnitude-serve.log 2>&1 &
~/.magnitude/bin/magnitude status
```

- The CLI-only install lives under `~/.magnitude/cli/<version>` with the command
  at `~/.magnitude/bin/magnitude`; the download is signed and checksum-verified.
  No root, no package manager. An optional desktop app exists for macOS 15+.
- Models live under `~/.magnitude/models`; `~/.magnitude/cache` holds compiled
  kernel/assessment records (**do not delete**; the 17.5 GB EQ4+projector+drafter
  download took ~45 min and compiling/optimizing ~6 min on the first pull). Logs are under
  `~/.magnitude/logs` (`service.log`) and the serve stdout log.
- Model management while `serve` runs:
  `magnitude models show <owner/repo[:QUANT]>`,
  `magnitude models pull <owner/repo:QUANT>`,
  `magnitude models list`, `magnitude models load <model-id>`,
  `magnitude models stop <model-id>`. `models show` works without a served
  model if the service is running; it estimates speed/memory/context fit.
- The service may die silently if an older `serve` was started without
  redirecting stdin or if a concurrent test session kills processes on the
  Mac. Always restart with `</dev/null` and verify `magnitude status` and
  `GET /v1/models` before running a benchmark. Do not run a second 30B model
  on the same 48 GB Mac (two loaded models caused swap use and were stopped).

## API

Base URL on loopback: `http://127.0.0.1:10100`

| Route | Purpose |
| --- | --- |
| `GET /health` | liveness |
| `GET /inference/v1/models` | available/loaded models (includes `supported_parameters`, context, efforts) |
| `POST /inference/v1/chat/completions` | OpenAI Chat Completions, JSON or SSE |
| `POST /inference/v1/responses` | OpenAI Responses API |
| `POST /inference/anthropic/v1/messages` | Anthropic Messages |

- `MAGNITUDE_PORT` or `network.port` in `~/.magnitude/config.json` changes
  the port (default 10100). There is **no `/status`** route (HTTP 404), so
  Splash-only diagnostics such as `scripts/hard_gates.py` `stability` and
  `scripts/bench_ttft.py` peak-memory read fail as a harness limitation.
- Supported chat parameters for Muse Glimmer EQ4: `max_tokens`, `tools`,
  `tool_choice`, `structured_outputs`, `response_format`, `reasoning`,
  `reasoning_effort` (`none`, `low`, `medium`, `high`, `xhigh`; default
  `xhigh`). Vision is supported through the optional
  `mmproj-Muse-Glimmer-1.5-30B-INT4.gguf` projector (pulled automatically).
- Sampling defaults per model live in `~/.magnitude/config.json` under
  `models.sampling.<model-id>` with keys `temperature`, `topP`, `topK`,
  `minP`, `repetitionPenalty`, `presencePenalty`, `frequencyPenalty`
  (camelCase `topP`/`topK`). For T25 we set
  `{"temperature":1.0,"topP":0.95,"topK":64}` to match the Splash/T15
  baseline; the client-sent values still win.
- To use the repo scripts, which assume `<host>:<port>/v1/...` and a default
  `reasoning_effort=low`, run `scripts/magnitude_v1_proxy.py` on port 8000
  on the Mac (`/v1/*` is forwarded to `/inference/v1/*` and missing
  `reasoning_effort` is injected from `MAG_REASONING_EFFORT`, default `low`),
  then use the normal SSH tunnel `ssh -N -L 8000:127.0.0.1:8000 macbook`.

## Muse Glimmer 1.5 30B Elastic quant

Repo: <https://huggingface.co/magnitudedev/Muse-Glimmer-1.5-30B-Magnitude>
(revision `ace4b7c9f36463ceee637d2dbf6bca306ad908a6` at test time). The EQ
weights use custom `ggml_type` IDs 10101-10108 and **standard llama.cpp/Splash
cannot load them**.

| Tier | Folder | Weights | Total download (with projector + DFlash2 drafter) | Vendor Top-1 vs BF16 |
| --- | --- | ---: | ---: | ---: |
| Compact EQ2 | `EQ2/` | 7.00 GB | ~10.5 GB | 87.4% |
| Balanced EQ3 | `EQ3/` | 10.45 GB | ~14.0 GB | 92.2% |
| Precise EQ4 | `EQ4/` | 13.95 GB | 17.5 GB (13.9 + 1.66 projector + 1.88 drafter) | 95.1% |

`magnitude models show magnitudedev/Muse-Glimmer-1.5-30B-Magnitude` on the
M4 Max recommends **EQ4** (`Fits in memory`, ~38 tok/s estimated, 1M served
context, `Magnitude DFlash2 for Muse Glimmer 1.5 30B` drafter). Measured at
load: 23.7 GB memory (weights 15.8 GB + 1M context 6.5 GB + overhead 1.4 GB);
observed RSS around 18 GB idle/at short context. `models.sampling` and all
state are managed through the CLI/config; model IDs are
`hf:magnitudedev/Muse-Glimmer-1.5-30B-Magnitude/EQ4/Muse-Glimmer-1.5-30B-EQ4.gguf`.

## Test notes (T25 summary; full numbers in results report)

- Hard gates 13/14 (only `stability` fails on missing Splash `/status`), all
  functional tool/format gates pass; needles 8k/32k/128k passed.
- ToolCall-15 100/100; local-agent-evals runner 100%, briefing 12/12, shuffle
  6/6; coding-agent-bench v4 mean 91.0% (3 runs); real tasks 15/18, pass^3 4/6;
  vision smoke passed.
- Speed is much slower than Splash on the same Mac: real tasks median 184.6 s
  vs 58.4 s with Splash, coding-bench ~15-23 tok/s observed, needle 128k
  808.4 s vs 396.7 s. Long-context 1M config fits in 23.7 GB, but Splash has
  comparable 1M capacity with 8-bit KV; no speed/memory win for daily use.
- Full report: [magnitude-glimmer-elastic.md](../benchmarks/results/magnitude-glimmer-elastic.md).
