# Qwen4-35B-A3B

Alibaba's open-weights MoE model (Apache 2.0), released around 2026-12-03/04. 35B total parameters, ~3B active per token, accepts text, image, and video. Best local choice for **speed** and **long context**, and the recommended model for contexts above ~64k.

## Quantizations

| Build | Size | Notes |
| --- | ---: | --- |
| Strata Balanced | 22.6 GB | Selects same token as original in 96.8% of cases per Strata; needs an extra table read from SSD (11.5 GB) |
| ISTA Q3_K | 16.6 GB | 99.8% of original score with 6 GB less; extra table 21.8 or 41 GB on SSD |
| mlx-community oQ4e-mtp | 35 GB | Used in some M4 Max 48 GB oMLX measurements (tight fit) |
| Strata Compact | 11.5 GB | 1M-context memory saver but loses quality |

Strata's own packages use `.strata` files tied to the Strata engine; switching to Splash or llama.cpp requires another download. Strata 0.2.45 added direct pure-GGUF loading on Apple Silicon.

## Performance and memory

- M4 Max 48 GB, oMLX (measurement reported on macOS 27.2.1): **135-143 tok/s at 1k context**, 64 tok/s at 32k.
- Community M4 Max oMLX: 104-133 tok/s at 4k, 117-118 at 32k, 93-100 at 128k; prefill ~1,400 tok/s (reads a 10k prompt in ~7 s).
- Memory estimates: weights 23-27 GB + KV cache at 400k 8.4 GB (16-bit) / 4.2 GB (8-bit) -> ~31-35 GB total; practical 400-500k, more with 8-bit cache.
- 1M context: Strata Balanced 22.6 GB + 10.7 GB (8-bit KV) -> ~33 GB total, tight and only with 8-bit cache. ISTA Q3_K 16.6 GB -> ~26 GB with 8-bit cache.
- Author warning: Qwen4 with 512k cached generation ran at ~190-117 tok/s on M5 Ultra 96 GB across engines (Splash 368, Strata 220, oMLX 117, llama.cpp 113 tok/s).

## Configuration gotchas

- **Do not run Qwen4 in oMLX on macOS 15**: open bug jundot/omlx#6367 crashes the whole Mac (reported on an M4 Max). Community measurement was on macOS 27.2.1. Our Mac has macOS 26.4+, outside macOS 15.
- On oMLX, enable **SSD N-gram Offload** for Qwen4: without it the process reaches 34-36 GB, near the ~36 GB GPU limit; with it a similar-size version stayed at ~27 GB.
- Strata settings: drafting (MTP/DFlash) on; Qwen4 loop add-on off (about 1/3 slower with no clear quality gain); reasoning with temperature 1.0, top-p 0.95, top-k 20.
- Sampling (from research): temperature 1.0, top-p 0.95, top-k 20 during reasoning.

## Benchmarks

See [published benchmarks](../benchmarks/published.md). Qwen4 trails Glimmer on published code/agent scores (DeepSWE 63.0 vs 74.1, Terminal-Bench 21.2 vs 34.9) but generates faster and uses more tokens per task (205k vs 66k).

## Test results (T17, completed 2026-12-29)

Tested with Splash 1.9.1, `incoai/Qwen4-35B-A3B-DFlash2` draft, `--reasoning-effort low --persistent-cache --idle-release off --max-memory 36G`, server defaults (temperature 1.0, top_p 0.95, max_tokens 32,768). Full results: [model-selection.md](../benchmarks/results/model-selection.md#qwen4-35b-a3b).

- Hard gates 14/14 (peak 23.3 GB; needles 8k/32k/128k); vision 15/15.
- ToolCall-15 93/100 (28/30).
- coding-agent-bench v4 mean **62.2%** (3 runs: 61.1%, 67.4% with a regex timeout excluded, 58.0%).
- local-agent-evals: runner **66.7%** (Net Frontier Tax; tool calling 36/36, self-healing 0/10 both turns starved at 2,048 eval tokens, math 5/5), briefing pass^3 **11/12**, shuffle strict **6/6**. **Correction 2026-12-31:** the runner 66.7% was a Splash config artifact (`--reasoning-effort low` + runner `--think false` does not disable thinking). With `--reasoning-effort none` + `--think false` = **100%** (8/10 -> 10/10); with `--reasoning-effort low --thinking-token-budget 1024` + `--think true` = **100%** (10/10 -> 10/10). Recalculated suites average 85.07%, composite ~49.95; ranking unchanged. See [runner-thinking-budget.md](../benchmarks/results/runner-thinking-budget.md).
- Own real tasks: **6/18 (33.3%)**, pass^3 1/6 (RT-03 only); RT-01, RT-04 and RT-05 0/3, RT-02 2/3, RT-06 1/3; no timeouts.
- TTFT/decode: 1k cold 0.68 s / 187 tok/s; 10k cold 5.71 s; 64k 38.9 s; 128k 85.4 s; 400k (447,598 tokens) 297.9 s at 25.8 GB peak. All sizes fit within 36G.
- Conclusion: fastest model in the roster (cold TTFT and decode) and the only one measured at 400k, but the weakest quality scores of the three complete models. Raw files: `hard-gates-qwen4.json`, `vision-qwen4.json`, `toolcall15-qwen4.json`, `coding-agent-bench-qwen4_r1..3.json`, `local-agent-evals-*-qwen4.json`, `real-tasks-qwen4.jsonl`, `ttft-qwen4.csv`.

## Unsloth Dynamic v3.5 GGUF on llama.cpp (T21 — 2026-12-31)

Tested **unsloth/Qwen4-35B-A3B-GGUF** **UD-Q3_K_XL** (2 shards, 30.9 GB; mmproj-F16 downloaded but not loaded) on **llama.cpp b13806** (commit 333ab2e26), macOS 27.3.1, macOS arm64 prebuilt under `~/llm/bin/llama-b13806`. Server: `-c 196608 -ctk q8_0 -ctv q8_0 -fa on --jinja --reasoning-effort low --reasoning-format deepseek --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 --repeat-penalty 1.0 --presence-penalty 0.0 --seed 42 -np 1 --metrics` (MTP tensor blk.40 ignored; Flash Attention over K/V rows disabled on this build; preserve-reasoning on by template default). Results: 1k chat cold TTFT **1.681 s fresh-load** (1.127 s after warm-up) vs Splash T17 0.681 s; cached 0.079–0.096 s; decode **72–73 tok/s** vs 145–187; RSS **33.4 GB** vs 21.5 GB. Hard gates **13/14** (only `stability` fails on llama.cpp `/status` 404; `needle_128k` needs 196608 context because its prompt is 142,540 tokens, passed in 206 s), **ToolCall-15 100/100** (30/30; Splash Qwen4 was 93/100), **RT-03 pass** (1/1, 83.9 s, 4/4 hidden tests). Verdict: UD3.5 works with strong quality smoke, but is ~1.7–2.5x slower at prefill and ~2x at decode with ~12 GB more RSS; **no basis to replace the Splash Qwen4 build**. Report: [gguf-qwen4-ud35.md](../benchmarks/results/gguf-qwen4-ud35.md); plan: [2026-12-28-unsloth-ud35-qwen4.md](../plans/2026-12-28-unsloth-ud35-qwen4.md); issue [#22](https://github.com/wakim/local-llm/issues/22).

## Strata test (T24, partial — 2026-12-31)

Strata 0.2.48 (Control 0.1.100, Qwen4 engine 0.1.100) with the official **Balanced** package (23 GB `.strata` + 11 GB PLE-Q4 + MTP + Vision, ~35 GB), 512k context, MTP drafting, loop off, thinking on / effort high, sampling temp 1.0 / top_p 0.95 / top_k 20. The 512k-context launch left 0 of 10240 expert slots resident (engine warned decode is PCIe/CPU bound; experts from SSD); GPU working set 30.3–36.0 of 37.4 GiB. Measured 1k–64k (fresh server restart per size): cold TTFT **3.709 s** at 1k / 14.837 s at 5k / **33.627 s** at 10k / 106.832 s at 30k / **292.833 s** at 64k vs Splash T17 0.681 / 2.628 / 5.705 / 13.177 / 38.928 s — **5.4–8.1x slower prefill**; decode **55–102 tok/s** vs 128–190; cached TTFT 0.061–0.145 s (equal/better). First-ever cold run at 1k was 23.254 s incl. 19.17 s Metal prompt-kernel compile. **400k extrapolated ~1,900–2,400 s (32–40 min) vs Splash 297.9 s**; 128k cancelled and 400k not run; hard gates, ToolCall-15 and real task skipped at user request. Verdict: works but **not supported as a Splash replacement for Qwen4**. Report: [strata-qwen4.md](../benchmarks/results/strata-qwen4.md); raw: [ttft-strata.csv](../benchmarks/results/ttft-strata.csv); plan: [2026-12-29-qwen4-strata.md](../plans/2026-12-29-qwen4-strata.md); issue [#26](https://github.com/wakim/local-llm/issues/26).

