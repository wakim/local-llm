# Strata 0.2.48 for Muse Glimmer 1.5 30B on the M4 Max (T13)

Tested on 2026-12-31 on the M4 Max 48 GB Mac (macOS 27.3.1) as an experiment
outside the model-selection round. Issue: [#14](https://github.com/wakim/local-llm/issues/14).
Model card: [muse-glimmer-1.5.md](../../models/muse-glimmer-1.5.md).
Engine notes: [strata.md](../../engines/strata.md).

**Status: COMPLETE — 2026-12-31.** The 2026-12-23 Metal blocker is fixed
(Strata 0.2.42+, AIR v27): Strata 0.2.48 loads Glimmer and serves the OpenAI
API on macOS 27.3.1. However, on this M4 Max it is **much slower than Splash
1.9.1**: ~2.3x slower cold prefill, ~5x slower decode at the ~10.7k prompt,
and ~9 GB more memory. Not supported as a Splash replacement for Glimmer.
The engine and the SSH tunnel were stopped at the end.

## Setup

- Engine: **Strata 0.2.48** (CLI / Control **0.1.100**, main engine 0.1.98,
  Glimmer engine **0.1.99** `macos-arm64-metal`). Updated 2026-12-31 from
  0.2.47 / Control 0.1.99 with `strata update --yes` (no sudo).
- Weights: official Strata Glimmer **GSQ-RCO IQ3_S**:
  `Muse-Glimmer-1.5-30B-GSQ-RCO-IQ3_S.gguf` (13 GB) + DFlash2 drafter
  `dflash-Muse-Glimmer-1.5-30B-Q4_K.gguf` (1.5 GB) + vision projector
  `mmproj-Muse-Glimmer-1.5-30B-Q8_0.gguf` (1.9 GB) = 15.5 GB total, already
  on the Mac under `~/.local/share/strata/Strata-data/models/glimmer/`.
  Served model ID: `glimmer-gsq-rco-iq3_s`.
- Launch flags:
  `strata launch --model GSQ-RCO-IQ3_S --family glimmer --context 32k --drafting auto --parallel 1 --tune skip --no-tui --yes --port 8000 --access local`.
  Engine arguments: `--ctx 32768 --parallel 1 --kv auto --draft
  dflash-Muse-Glimmer-1.5-30B-Q4_K.gguf --mmproj mmproj-...-Q8_0.gguf
  --vision-mode gpu`; Metal, 52 layers, fp16 KV (init 4096, max 32768),
  DFlash enabled (`dflash=1`), one slot, 512-token chunks.
- Sampling: server defaults **temperature 1.0, top_p 0.95, top_k 64** (same as
  the Splash/T15 baseline); no `reasoning_effort` parameter was sent (Strata
  default).
- Memory: engine log reports `rank 0 device bytes 31356498048 (29.20 GiB)`
  (weights repacked plus 14.16 GiB tile overhead); `strata status` showed GPU
  29.6 of 37.4 GiB. Strata has no `/status`, so `bench_ttft.py` left
  `peak_mem_gb` blank; the CSV was filled with **29.2 GB** from the engine log.
- Startup: `strata launch` reached Ready in under ~40 s (launch log "Loading
  the model... 15 s").

## Results — agent ~10.7k prompt, 3 runs on the same server

Raw: [ttft-strata.csv](ttft-strata.csv). Same deterministic prompt and
`scripts/bench_ttft.py --kind agent --target-tokens 13150 --runs 3 --label cold`
as the Splash baseline; prompt token count differs slightly (10,338 vs 10,389)
because of the tokenizer.

| Run | Prompt tokens | TTFT | Prefill tok/s | Decode tok/s | Peak memory |
| --- | ---: | ---: | ---: | ---: | ---: |
| `cold-1` (uncached) | 10,338 | **50.284 s** | 206 | 21.6 | 29.2 GB (device) |
| `cold-2` (prefix hit) | 10,338 | 0.349 s | — | 21.6 | 29.2 GB |
| `cold-3` (prefix hit) | 10,338 | 0.371 s | — | 21.6 | 29.2 GB |
| Splash 1.9.1 baseline `cold-1` | 10,389 | 22.194 s | 468 | 107.0 | 20.5 GB |
| Splash 1.9.1 baseline cached | 10,389 | 0.243–0.244 s | — | 107.5 | 20.6 GB |

- Cold prefill: **50.3 s vs 22.2 s = 2.27x slower** (206 vs 468 tok/s).
- Prefix-cache hit: **0.35–0.37 s vs 0.24 s = ~1.4–1.5x slower**.
- Decode: **21.6 tok/s vs 104–108 tok/s = ~4.9x slower**.
- Memory: **29.2 GB vs 20.5–20.6 GB = ~9 GB more (~+42%)**.
- `cold-2` and `cold-3` are in-memory prefix-cache hits after the run-1 prefill
  (same server, no restart); persistent cache across restarts and longer
  contexts were not tested.

## Verdict

Strata 0.2.48 works for Glimmer 1.5 on the M4 Max running macOS 27.3.1, but it
is far behind Splash 1.9.1 on every metric measured here. **Not supported as a
replacement for Splash**; T13 is closed with this result. T24 (Qwen4-35B-A3B
on Strata) later closed partial on 2026-12-31 with the same conclusion
(5.4–8.1x slower cold prefill, 400k extrapolated ~32–40 min); see
[strata-qwen4.md](strata-qwen4.md).

```bash
# On the Mac (after `strata update`), one model at a time:
/Applications/Strata.app/Contents/Resources/control/bin/strata launch \
  --model GSQ-RCO-IQ3_S --family glimmer --context 32k --drafting auto \
  --parallel 1 --tune skip --no-tui --yes --port 8000 --access local

# On the Windows PC through the tunnel (ssh -N -L 8000:127.0.0.1:8000 macbook):
python scripts/bench_ttft.py --kind agent --target-tokens 13150 --runs 3 --label cold \
  --engine strata --model glimmer-gsq-rco-iq3_s \
  --csv docs/benchmarks/results/ttft-strata.csv
```
