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

Planned; see [2026-12-31-agnes-31-flash.md](../plans/2026-12-31-agnes-31-flash.md)
and issue [#31](https://github.com/wakim/local-llm/issues/31). No test has run
on this hardware yet (Mac was off on 2026-12-31; download pending user
approval).