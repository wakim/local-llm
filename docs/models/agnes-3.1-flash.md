# Agnes 3.1 Flash

Open-weight sparse MoE vision-language model from Agnes AI, released on Hugging
Face on 2026-12-31 under Apache 2.0. Claimed for agentic coding, reasoning and
long context.

- Model: <https://huggingface.co/Agnes-AI/Agnes-3.1-Flash>
- GGUF (Preyazz, vision + imatrix): <https://huggingface.co/Preyazz/Agnes-3.1-Flash-GGUF>
- GGUF (analogalok, text only): <https://huggingface.co/analogalok/Agnes-3.1-Flash-GGUF>
- Announcement thread: <https://x.com/analogalok/status/2138599012190351643>
- Docs: <https://wiki.agnes-ai.com/en/docs/agnes-31-flash>

## Architecture

| Property | Value |
| --- | --- |
| Parameters | ~63.6B total: ~42B language model + 20B n-gram PLE table (host memory) + 0.9B MTP module + 0.45B vision encoder |
| Active per token | ~4.4B |
| Architecture | Hybrid decoder-only: 48 layers, pattern 3 x (Gated DeltaNet -> MoE) + 1 x (sparse attention -> MoE); 256 routed experts top-8 + 1 shared, expert intermediate 512; n-gram table 10,000,000 entries per layer |
| Context | 1,048,576 tokens (configuration limit; hybrid attention keeps KV state small) |
| Modality | Text, images, video frames (Qwen3-VL-style 27-layer ViT, 0.45B) |
| Thinking | Thinking on/off plus reasoning effort low/medium/high/xhigh |
| Tool calling | Native, OpenAI-compatible; verified by the GGUF packer with multi-turn tool roundtrip |
| Languages | English and Chinese |
| Weight format | BF16 safetensors, 37 shards, 127 GB, custom Transformers code + vLLM plugin in `vllm_plugin/` |

## Quantization and runtime

| Build | Size | Notes |
| --- | ---: | --- |
| BF16 (official) | 127 GB | Needs ~84 GB GPU + ~41 GB host RAM + vLLM test build |
| Preyazz IQ4_XS (imatrix) | 33.3 GiB | llama.cpp; n-gram table Q4_0 ~10.5 GiB kept in host RAM; +0.40% PPL vs Q8_0; Q4_K_M 36.1 GiB also published; mmproj-F16 858 MiB / BF16 861 MiB |
| analogalok Q4_K_M | 35.08 GiB | llama.cpp, mainline `qwen4exp` backend, b13852+; PLE table IQ4_NL ~10.5 GiB; MTP-2 (+27% decode, 69.1% acceptance); appears text-only (no mmproj listed) |

- Both packs target **mainline llama.cpp `qwen4exp`** (builds b13852+ or HEAD),
  no custom fork; `-ngl 999 -fa on --jinja`, PLE table on CPU via
  `-ot "per_layer_token_embd.weight=CPU"`, `--reasoning off` or
  `chat_template_kwargs {"enable_thinking": false}` to disable thinking.
- Packer tips (analogalok): `--spec-type draft-mtp --spec-draft-n-max 2`,
  `--presence-penalty 1.0` to stop long thinking loops.
- Packager-reported speed (AMD Ryzen AI Max+ 395, 128 GB, Vulkan): 43-44 tok/s
  decode, 1,064-1,138 tok/s prefill (pp512), 40-43 tok/s at 128k-1M with
  IQ4_XS. No Apple Silicon measurement yet.
- No Splash, oMLX, Strata or MLX build is known as of 2026-12-31.

## Published benchmarks (vendor numbers)

Own harness, temperature 1.0, top_p 0.95, top_k 20, reasoning effort xhigh,
thinking on; comparators from Artificial Analysis (Max effort) / Qwen4 xhigh.

| Benchmark | Agnes 3.1 Flash | GPT-6 Luna | Claude Opus 4.8 | Qwen4-35B-A3B | GLM-5.3 Flash |
| --- | ---: | ---: | ---: | ---: | ---: |
| DeepSWE 1.1 | **73.45** | 66.6 | 59.0 | 61.8 | 63.4 |
| Terminal-Bench 4.1 | 27.87 | 12.6 | 21.7 | 21.7 | **32.8** |
| HLE-Diamond | **23.80** | 22.2 | — | 11.1 | 18.2 |
| GPQA-Diamond | 85.86 | — | **92.0** | 86.9 | 91.2 |
| MMMU-Pro (Standard) | 74.05 | **80** | 78.9 | 76 | — |
| OfficeQA Pro v2 | **34.40** | — | 32.2 / 34.4 | — | — |
| Terminal-Bench-Science v0.1.0 | **14.90** | 8.6 | — | 5.2 | 4.8 |
| tau3-Banking | 28.90 | **40.2** | 34.2 | — | 47.2 |
| AA-Omniscience accuracy | **39.33** | 38.67 | — | 18.33 | 29.33 |
| AA-Omniscience non-hallucination | **28.02** | 19.02 | — | 80.00 | 61.79 |
| AA-Omniscience net | -4.33 | -11.00 | — | 2.00 | 2.33 |

Weak spot: knowledge calibration (it answers much more often and hallucinates
more); weak tau3-Banking; vendor numbers, no independent evaluation yet.

## Test results (T29)

Screening battery on the M4 Max 48 GB (2026-12-31), llama.cpp b13876,
Preyazz IQ4_XS + mmproj-F16, 131072 context, `--reasoning-effort low`,
`--presence-penalty 1.0`, `--think true` for local-agent-evals. **Verdict: does
not advance** under the pre-declared T26 rule (runner 66.7% < 80%).

| Test | Result |
| --- | --- |
| Hard gates (needle 8k/32k) | 12/13; only `stability` fails (llama.cpp has no Splash `/status`) |
| ToolCall-15 | 93/100 (only TC-12 failed) |
| local-agent-evals runner | 66.7% (Net Frontier Tax; tool calling 36/36, math 5/5, self-healing 0/10 starved at 2,048 tokens) |
| briefing / shuffle | 12/12 pass^3 / 6/6 strict, 0 hijacks |
| Own real tasks (RT-01/03/05 x 1) | 2/3 (RT-01 pass 110.3 s, RT-03 pass 93.6 s, RT-05 fail 105.7 s) |
| Vision smoke | 5/5 |
| TTFT/decode | cold 1.4 s (1k) / 7.2 s (5k) / 16.8 s (10k) / 39.2 s (30k); prefill 970 / 685 / 674 / 664 tok/s; decode 55-57 tok/s; RSS ~27.3 GB |
| MTP `--spec-type draft-mtp --spec-draft-n-max 2` | 61.8 tok/s with 32% acceptance vs 62.2 without; not used |

Report: [screening-agnes-31-flash.md](../benchmarks/results/screening-agnes-31-flash.md).
[Plan](../plans/2026-12-31-agnes-31-flash.md), issue
[#31](https://github.com/wakim/local-llm/issues/31).

Follow-up (2026-12-31): the runner 0/10 was thinking-budget starvation at the
runner's 2,048-token cap. With the server started with `--reasoning-budget
1024` and the standard runner (`--think true`) the runner scored **96.7%
Unattended Ready** (9/10 -> 9/10); `--reasoning off` + `--think false` gave
66.7% (9/10 -> 0/10, no starvation); a self-heal budget of 8,192 gave Turn 2
9, 10, 9 /10 over 3 trials. See
[runner-thinking-budget.md](../benchmarks/results/runner-thinking-budget.md).
The pre-declared T29 verdict is unchanged until a full re-screen with amended
flags.