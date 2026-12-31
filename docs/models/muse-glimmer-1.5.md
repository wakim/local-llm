# Muse Glimmer 1.5 30B

Meta's open-weights ~30B **dense** model released on 2026-12-18. It leads most published code and agentic benchmarks among the local candidates, at the cost of slower generation and much slower prompt reading than the MoE Qwen4-35B-A3B.

## Why it is the primary model

- Best code/agent benchmark scores among models that fit in 48 GB (see [comparison](comparison.md)).
- Fits comfortably in 48 GB: MLX 4-bit build ~18.6 GB, leaving room for long context KV caches and other apps.
- Native context: **1,048,576 tokens** without YaRN (per Splash docs). Memory estimates: 400k KV cache = 5.5 GB (16-bit) / 2.7 GB (8-bit) -> ~23 GB total; 1M KV = 14 / 7 GB -> ~24 GB total with 8-bit.
- Strong efficiency in tokens per coding task (~66k vs ~205k for Qwen4 published), which partly offsets slower tokens/s.

## Quantizations and downloads

| Build | Size | Notes |
| --- | ---: | --- |
| **Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX** | ~18.6 GB | Recommended for Splash. Meta QAD INT4 lossless repack to MLX affine 4-bit g128; BF16 vision tower; KL vs Meta BF16 0.074 mean (code 0.023, prose 0.054, agentic 0.114); Shiftedx Bench 124/134 Splash, 125/134 oMLX; M4 Max 64 GB ~95 tok/s greedy avg, 532 tok/s prefill (Splash 1.9.0 + DFlash2) |
| Unsloth UD-Q5_K_XL (GGUF) | 21.8 GB | Chosen provider quality pick when memory allows more bits; works across engines |
| Meta INT4 official (GGUF `INT4-Q4_K`) | 15.7 GB (15.686 GB) | Good lighter official alternative; used in many Splash/llama.cpp examples |
| lmstudio-community MLX 4-bit | ~17 GB | Generic MLX 4-bit conversion (listed in oMLX-supported conversions) |
| ISTA-DASLab IQ3_XXS (GGUF) | 12.6 GB | Retains ~99.7% of full score per ISTA; best when memory is tight |
| Meta NVFP4 | - | Supported by Splash 1.9.0+; less tested in our notes |

Avoid third-party "uncensored"/"abliterated" modifications; they are not the original models.

## Sampling and reasoning

- Sampling (from Meta, used by Shiftedx tuned config): **temperature 1.0 / top-p 0.95 / top-k 64**.
- Reasoning effort:
  - `low`: tuned by Shiftedx; quality 41-42/50, agentic 28-30/30, ~11k quality tokens, 124-125/134 on Shiftedx Bench.
  - `xhigh` (default per Meta): quality 40/50, agentic 28/30, 63k tokens, 120/134.
  - `medium`: 43/50 quality, 26/30 agentic, ~30k tokens.
  - Effort barely moves score but `xhigh` costs ~5x tokens; long-horizon agents may still prefer `high`/`xhigh`.
- Splash: `--reasoning-effort low` pins effort for every request; default Mixture sampling applies when the client sends none, but client-sent sampling is respected.

## Engine notes

### Splash (recommended)

~~~bash
splash serve --model Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX --reasoning-effort low
~~~

- Requires Splash >= 1.9.0 and macOS 26.4+ on M3 or newer.
- DFlash2 draft is auto-installed (`meta-models/Muse-Glimmer-1.5-30B-assistant`).
- Benchmark from the model author on M4 Max 64 GB, 1 request, greedy:

| Engine | code | prose | agent | JSON | avg | prefill | first token, 10.7k agent prompt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Splash 1.9.0 + DFlash2** | 95 | 57 | 87 | 142 | **~95** | **532 tok/s** | **21.5 s** |
| oMLX 0.8.7 + DFlash2 block 8 | 67 | 59 | 59 | 79 | 66 | 251 tok/s | 43.3 s |
| No draft | 30 | 30 | 30 | 30 | 30 | - | - |

- With tuned sampling (temperature 1.0): Splash ~67 tok/s single-stream, 106 tok/s combined across 4 streams.
- Splash splits each FFN across the Neural Engine for faster prefill.
- 1.9.1 improves Glimmer decode up to 15% via optimized Q4_K kernels and adds 4-bit KV (`--kv-format q4_gs32_zpf16`, 39% less memory per token in full-attention layers; sliding-window layers stay BF16).

### Magnitude 0.3.59 + Elastic EQ4 (tested in T25, 2026-12-30)

Magnitude's `EQ4` (Precise) quant of Glimmer is 13.95 GB plus a 1.66 GB vision
projector and 1.88 GB DFlash2 drafter (17.5 GB total), served on 1M context with
23.7 GB accounted memory. Sampled at temperature 1.0 / top-p 0.95 / top-k 64
with `reasoning_effort=low` (injected by the local /v1 proxy; Magnitude's own
default is xhigh). Full suite results: ToolCall-15 **100/100**,
coding-agent-bench v4 mean **91.0%** (871/750/837 of 900), local-agent-evals
runner **100%** / briefing 12/12 / shuffle 6/6, real tasks **15/18** (pass^3
**4/6**), vision 15/15. However, it is **much slower** than Splash on this M4
Max: cold TTFT 54.4 s vs 22.2 s at ~10k, 416.8 vs 163.5 s at 64k, 990.4 vs
464.1 s at 128k, 4,893.6 vs 2,364.8 s at 400k; decode ~15-20 tok/s at 64-128k
and 8-10 tok/s at 400k; real tasks median 184.6 s vs 58.4 s. Under the T25
pre-declared criteria it is **not supported as a replacement for Splash**; the
suite quality holds, but speed drops ~2-3x and pass^3 loses one task. Details:
[magnitude-glimmer-elastic.md](../benchmarks/results/magnitude-glimmer-elastic.md),
engine notes [magnitude.md](../engines/magnitude.md).

### Strata 0.2.48 (tested in T13, 2026-12-31)

Strata 0.2.48 (Control 0.1.100, Glimmer engine 0.1.99) runs the official
**GSQ-RCO IQ3_S** GGUF (13 GB) with DFlash2 Q4_K drafter and Q8_0 projector
(15.5 GB total) on macOS 27.3.1, 32k context, fp16 KV, drafting auto. At the
~10.7k agent prompt: cold TTFT **50.3 s** (206 tok/s prefill) vs 22.2 s (468
tok/s) on Splash 1.9.1, cached TTFT 0.35–0.37 s vs 0.24 s, decode **21.6
tok/s** vs 104–108 tok/s, device memory **29.2 GiB** vs 20.5–20.6 GB.
The Metal blocker is fixed, but on the M4 Max 48 GB Strata is ~2.3x slower at
cold prefill and ~4.9x slower at decode with ~9 GB more memory: **not
supported as a Splash replacement**. Details:
[strata-glimmer.md](../benchmarks/results/strata-glimmer.md); engine notes
[strata.md](../engines/strata.md).

### oMLX (fallback / alternative)

Minimum oMLX >= 0.8.7. Example `model_settings.json` from the model author (replace `<dir-name>` and the absolute draft path):

~~~json
{
  "version": 4,
  "models": {
    "<dir-name>": {
      "dflash_enabled": true,
      "dflash_draft_model": "/abs/path/Muse-Glimmer-1.5-30B-assistant",
      "dflash_block_size": 8,
      "force_sampling": true,
      "temperature": 1.0,
      "top_p": 0.95,
      "top_k": 64,
      "chat_template_kwargs": { "reasoning_effort": "low" },
      "forced_ct_kwargs": ["reasoning_effort"]
    }
  }
}
~~~

oMLX settings that matter per the author: 4-bit drafter > 8-bit > BF16; block 8 > 6 > 16. oMLX 0.8.9 adds faster decode and Prefill Accelerator V2 support for Glimmer (see [oMLX](../engines/omlx.md)).

## Known caveats

- Dense architecture means lower tok/s than Qwen4; long contexts (>64k) get slow to read. Measured on this M4 Max (Splash 1.9.1, int8 KV): prefill 468 tok/s at 10k, 391 at 64k, 276 at 128k and 169 at 400k; cold TTFT 22.2 s / 163.5 s / 464.1 s / ~39.4 min, decode falls from ~107 to ~49 tok/s, and peak memory rises from 20.5 to 23.1 GB at 400k (warm cache hits stay ~0.5 s). oMLX is slower: ~200-250 tok/s prefill, roughly 2.5 min for 32k and ~33 min for 400k. Use Glimmer for code up to ~64k in daily work; use Qwen4 for long contexts or quick answers.
- Tool-calling: an issue on the `splash-m1` fork (1.9.1-m1, issue paperniuk/splash#196) reported Glimmer MLX never emitted structured `tool_calls` on M1 Max while the same weights worked on oMLX 0.8.7. Validate tool calls on the official Splash build on M4 Max; fall back to oMLX if needed.
- Hard gates (2026-12-24, Splash 1.9.1): passed 14/14 deterministic checks (OpenAI compatibility, tool calls auto/required/restraint/loop, chained and parallel calls, exact JSON/enum/short answer, needle retrieval at ~7.9k/31.0k/123.5k prompt tokens, stability); see [results/hard-gates.md](../benchmarks/results/hard-gates.md).
- The 21.5 s first-token figure is cold prefill for a 10.7k prompt; subsequent turns hit prefix cache, and the [TTFT guide](../guides/optimize-ttft.md) covers reduction options.