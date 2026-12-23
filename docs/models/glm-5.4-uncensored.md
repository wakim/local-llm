# GLM-5.4 Uncensored (AtomicChat GSQ-RCO IQ1_M)

Experimental text-only GGUF quantization by AtomicChat, announced on 2026-12-23, based on Z.ai GLM-5.4.

- Source post: <https://x.com/atomic_chat_hq/status/2135871422903824740>
- Model: <https://huggingface.co/AtomicChat/GLM-5.4-Uncensored-GSQ-RCO-GGUF>
- Base: `zai-org/GLM-5.4-BF16` (GLM-5.4, 743B MoE, `glm-loop` architecture, 1M context, text only)

## Quantization

| Build | Size | Notes |
| --- | ---: | --- |
| Uncensored GSQ-RCO IQ1_M | 185.00 GB | 5 GGUF shards; load only `00001-of-00005` and keep all five together; SHA-256 sums provided |

- Quantized to 743B -> 185 GB with GSQ-RCO; refusal edit (abliteration, rank-one edit on 153 tensors) baked into the weights, no LoRA.
- 75 routed MoE blocks share a 167.98 GB expert budget; IQ1_M for routed projections, Q6_K for edited tensors, Q5_K output head.
- Vendor refusal check: English 1/32 (unedited 25/32), Russian 0/32; MMLU subset 52/64 vs 53/64 unedited; all 96 edited answers hit the length limit, so quality beyond short answers is unclear.

## Runtime and fit

- Needs a llama.cpp build with GLM Loop support ([PR #35707](https://github.com/ggml-org/llama.cpp/pull/35707)) or Atomic Chat/Atomic Engine support, which was still in progress at release.
- Upstream tested generation on eight 40 GB A100s. Long context, tool calls, and the proposed 12 GB GPU + 32/64 GB RAM + NVMe offload path are unverified.
- Our Mac (M4 Max, 48 GB unified memory, 1 TB SSD) can store the 185 GB download but cannot hold it in RAM; running it would require heavy SSD offload. The Windows PC (6 GB VRAM, 32 GB RAM) is not a target.
- Status: tracked as pending task T08 to evaluate later, once GLM Loop support lands. Not a local candidate for now.
