# Muse Glimmer 1.5 30B Thinkingless

Training-free weight-space edit of [Muse Glimmer 1.5 30B](muse-glimmer-1.5.md)
published by Ash_Eriga on 2026-12-29. It applies a closed-form rank-1 update
(`W + u vᵀ`) on 11 attention sites (ten `self_attn.o_proj` layers 3, 7, 11,
15, 19, 23, 27, 31, 35, 39 and `layer 51 self_attn.gate_proj`) fitted from
rollouts with zero gradient steps, distributed as 452 KiB F32 LoRA adapters
that apply at runtime to the base model.

- Merged BF16: <https://huggingface.co/Ash-Eriga/Muse-Glimmer-1.5-30B-Thinkingless> (~55.5 GB)
- GGUF (base + LoRA and merged): <https://huggingface.co/Ash-Eriga/Muse-Glimmer-1.5-30B-Thinkingless-GGUF>
- Base weights: `meta-models/Muse-Glimmer-1.5-30B` (Apache 2.0).
- Task: [T23 / issue #25](https://github.com/wakim/local-llm/issues/25), plan
  [2026-12-29-muse-glimmer-thinkingless.md](../plans/2026-12-29-muse-glimmer-thinkingless.md).

## Published claim (vendor numbers, not reproduced 1:1)

BF16 + DFlash-2, n=373 GPQA-Diamond + LiveCodeBench v6, `max_tokens=65536`,
temp 0.6, top_p 0.95, seed 42:

| Effort | Claim | Base | Thinkingless | Delta tokens | Truncations |
| --- | --- | --- | --- | --- | --- |
| high | −33% tokens, parity | 88.20%, 8.0k tok | 88.47%, 5.4k tok | −33.0% | 8 -> 2 |
| xhigh | −35% tokens ("100.30%") | 89.81%, 9.8k tok | 90.08%, 6.4k tok | −35.2% | 8 -> 1 |
| xhigh | orthogonal control: no compression | — | — | −0.6% | — |

Low/medium are explicitly not recommended (regressions on LCB hard).
The +0.27 pp at xhigh is McNemar p=1.000: read "100.30%" as non-inferiority,
not a real gain.

## Files and quantization

The merged GGUF quants keep the 11 edited tensors in exact BF16; Q4_K_M is
16.17 GiB (17.37 GB) and recommended. The adapter path (`--lora` on any base
Glimmer 1.5 GGUF) needs:

| File | Size | Notes |
| --- | ---: | --- |
| `adapters/thinkingless_lora.gguf` | 452 KiB (474,912 B) | Exact rank-1 F32 Thinkingless adapter; sha256 `8f816716…0dd4fe16` |
| `adapters/thinkingless_control.gguf` | 452 KiB (474,912 B) | Norm-matched orthogonal causal control; sha256 `d6730bef…1d93e884` |
| `adapters/meta.json`, `merge_fidelity.json` | — | Adapter metadata and per-tensor merge deltas |

Base GGUF used in our test: `unsloth/Muse-Glimmer-1.5-30B-GGUF`
`Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf` (15.69 GB, sha256
`638bff03…92d584fa`), the closest Q4_K_M-class base available (no plain
Q4_K_M base is published by unsloth/meta-models).

## Running on the Mac (llama.cpp)

Requires llama.cpp b13805+ (muse-glimmer support; we used b13806, macOS arm64 prebuilt):

~~~bash
llama-server -m base-ud-q4_k_xl.gguf --lora adapters/thinkingless_lora.gguf \
  --alias glimmer-lora --host 127.0.0.1 --port 8000 \
  -c 131072 --cache-type-k q8_0 --cache-type-v q8_0 -fa on \
  --jinja --reasoning-effort xhigh --reasoning-format deepseek \
  --temp 0.6 --top-p 0.95 --seed 42
~~~

`--reasoning-effort` accepts low/medium/high/xhigh (template map 8/32/256/512).
No MLX build exists yet and Splash cannot serve it; the merged BF16 (~55.5 GB)
does not fit 48 GB. Speeds from llama.cpp are not comparable to the Splash
roster: on this M4 Max 48 GB the Q4_K_XL base decoded at ~20.5–21.7 tok/s and
prefilled at ~145–197 tok/s (~865–906 s for a 128k-token needle prompt), with
~21–22 GB server RSS.

## Our test (complete, 2026-12-29/30)

Full report and raw JSON: [glimmer-thinkingless.md](../benchmarks/results/glimmer-thinkingless.md).
All five arms completed (lora/xhigh coding bench and control/xhigh finished on
2026-12-30); server stopped and Mac clean.

| Pair | Hard gates | ToolCall-15 | coding-agent-bench v2 | Reasoning tokens delta (gates / TC15 / coding / combined) |
| --- | --- | --- | --- | --- |
| base/high → lora/high | 13/14 → 13/14 | 93 → 100 | 481 → 481/500 | −29.9% / −25.4% / −26.2% / **−26.6%** |
| base/xhigh → lora/xhigh | 13/14 → 13/14 | 100 → 100 | 481 → 483/500 | −51.0% / −17.2% / −48.9% / **−44.9%** |
| base/xhigh → control/xhigh | 13/14 → 13/14 | 100 → 100 | 481 → 483/500 | −16.4% / −9.8% / +15.9% / **+9.0%** |

All arms passed the 13 functional hard gates (`stability` fails on llama.cpp
because the harness reads Splash's `/status`), had zero truncations, and kept
decode speed (~20–25 tok/s). Verdict: supported in substance — the token cut
is real with quality parity and the control does not compress overall; the
pre-declared ±5 pp band was not met exactly (high slightly smaller, xhigh
larger than claimed when coding is included).

## Caveats

- The rank-1 edit lives in 11 tensors; any quantization of the merged model
  keeps them in BF16, and the LoRA path isolates the edit on a shared
  quantized base.
- Whether the effect survives the Shiftedx QAD-INT4 MLX quantization used in
  Splash is untested.
- GPQA-Diamond/LiveCodeBench are not in this repo; our parity check uses hard
  gates, ToolCall-15 and coding-agent-bench.
