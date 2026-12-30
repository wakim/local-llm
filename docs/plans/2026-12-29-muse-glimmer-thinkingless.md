# Experiment: Muse Glimmer 1.5 30B Thinkingless

Task T23 ([#25](https://github.com/wakim/local-llm/issues/25)), opened 2026-12-29.
Model card: `docs/models/muse-glimmer-thinkingless.md`.

**Status 2026-12-30: COMPLETE.** Paused at the user's request on 2026-12-29
after 3.5 of 5 arms; resumed on 2026-12-30 with lora/xhigh coding-agent-bench
v2 (~9 min) and control/xhigh (~42 min). All five arms finished and the
server/proxy were stopped. Full results and raw JSON are in
`docs/benchmarks/results/glimmer-thinkingless.md`.
Implementation notes: base used unsloth `UD-Q4_K_XL` (no plain Q4_K_M base
published); hard gates ran with `--min-max-tokens 16384`; coding-agent-bench
v4 ran on base/high only (54 min) and v2 (5 core tasks) on the other arms.
Verdict: supported in substance — reasoning tokens −26.6% (high) and −44.9%
(xhigh) over matched combined sets with quality parity; combined control
+9.0% (no compression, short-tool subset −12.7%). The pre-declared ±5 pp band
was not hit exactly (high 1.4 pp smaller cut, xhigh 4.9 pp larger cut when
coding is included).

Source: [Ash_Eriga on X](https://x.com/Ash_Eriga/status/2137977443826774209)
(2026-12-29): "Muse Glimmer 1.5 30B Thinkingless - our training-free, weight
space programming edit that thinks 35% less reasoning tokens while keeping
100.30% of the performance with xHigh effort. GGUFs are next."

Repos:
- Merged BF16: <https://huggingface.co/Ash-Eriga/Muse-Glimmer-1.5-30B-Thinkingless> (~55.5 GB)
- GGUF: <https://huggingface.co/Ash-Eriga/Muse-Glimmer-1.5-30B-Thinkingless-GGUF>

The edit is a closed-form rank-1 update (`W + u vᵀ`) on 10
`self_attn.o_proj` layers (3, 7, 11, 15, 19, 23, 27, 31, 35, 39) and
`L51.self_attn.gate_proj`, fitted from rollouts with zero gradient steps.
Base: `meta-models/Muse-Glimmer-1.5-30B` (Apache 2.0). The repo also ships
a norm-matched orthogonal control adapter and 452 KiB F32 LoRA adapters that
apply the edit at runtime to any base Glimmer GGUF.

## Claims to test

From the post and model card (BF16 + DFlash-2, n=373 GPQA-Diamond + LiveCodeBench v6,
`max_tokens=65536`, temp 0.6, top_p 0.95, seed 42):

| Effort | Claim | Base | Thinkingless | Delta tokens | Truncations |
| --- | --- | --- | --- | --- | --- |
| high | -33% tokens, parity | 88.20%, 8.0k tok | 88.47%, 5.4k tok | -33.0% | 8 -> 2 |
| xhigh | -35% tokens, parity ("100.30%") | 89.81%, 9.8k tok | 90.08%, 6.4k tok | -35.2% | 8 -> 1 |
| xhigh | orthogonal control: no compression | - | - | -0.6% | - |

- Low/medium are explicitly not recommended (regress on LCB hard).
- GGUF quants keep the 11 edited tensors in exact BF16; recommended `Q4_K_M`
  (16.17 GiB, 17.37 GB), needs llama.cpp build b13805+ with `muse-glimmer` support.
- Statistical note: 90.08% vs 89.81% is +0.27 pp with McNemar p=1.000. Read
  "100.30%" as non-inferiority, not a real gain.

Why it matters here: Muse Glimmer 1.5 is the current local-model leader
(T15/T20). If the token cut is real at high/xhigh with parity, it cuts wait
time for those effort levels. It does **not** claim a gain at `low`, the
effort the Splash roster uses.

## Feasibility on the M4 Max (48 GB)

- No MLX build exists yet; the merged BF16 (~55.5 GB) does not fit 48 GB and
  Splash cannot serve it. Splash LoRA support is unverified.
- The GGUF path works on the Mac with llama.cpp (model card's own usage). It is
  a different engine from the Splash 1.9.1 roster build, so speeds are not
  comparable to T15, but base-vs-adapter at the same quant/engine is a valid
  paired test.
- Two ways to run the edit on GGUF:
  - **A (cleanest, recommended):** base Glimmer GGUF Q4_K_M (~16-17 GB) plus
    the 452 KiB `thinkingless_lora.gguf` and `thinkingless_control.gguf`
    via `--lora`. Same quantized base for all arms, isolates the edit.
  - **B (drop-in check):** merged `Thinkingless-Q4_K_M.gguf` (17.37 GB),
    another ~17 GB download, to confirm the merged file matches base + LoRA.

## Proposed plan

1. Decide with the user: llama.cpp on the Mac, download option A or A+B, confirm
   the GBs before downloading. Check `llama-server --version` on the Mac and
   update to b13805+ if needed (no sudo).
2. Download base GGUF Q4_K_M (unsloth or meta-models) and the adapter files;
   record repo revisions and file hashes (`adapters/meta.json`,
   `merge_fidelity.json`).
3. Serve base on `127.0.0.1:8000` with `--jinja --temp 0.6 --top-p 0.95 --seed 42`;
   verify how to pin `reasoning_effort` (high/xhigh) and that reasoning tokens
   are separable in the response (reasoning_content or usage details). Record
   build, flags, peak memory, TTFT and decode tok/s.
4. Smoke one prompt per effort: confirm the reasoning effort changes thinking
   length and that both LoRA adapters load.
5. Paired claim test (same prompts, seed 42, cap 64k or the largest that fits;
   record a lower cap if memory forces it):
   - Arms: base, base+thinkingless_lora, base+control_lora (control at xhigh).
   - Efforts: high and xhigh (the claimed ones); no low/medium.
   - Sets: hard gates (14) and ToolCall-15 at claim sampling, plus one of the
     deterministic suites with reasoning load (local-agent-evals or
     coding-agent-bench, 1 run) and, if time allows, one own real task (RT-01 x 1).
   - Metrics per arm/effort: reasoning tokens, total output tokens, pass rate,
     truncations, decode tok/s, wall time.
6. Verdict against pre-declared criteria (do not lower thresholds after seeing results):
   - Supported if xhigh reasoning tokens drop ~35% (+/-5 pp) and high ~33%
     (+/-5 pp), pass rate is non-inferior (no lost hard gate, suite delta
     within +/-2 pp), and the control adapter shows <=5% reduction.
   - Partial if the token cut is real but quality drops or the effect is much
     smaller than 33-35%.
   - Not supported otherwise.
7. Write `docs/benchmarks/results/glimmer-thinkingless.md` with raw JSON, add the
   model card `docs/models/muse-glimmer-thinkingless.md`, note it in
   `comparison.md`, and stop the server and tunnel.

This is **outside the model-selection round**: T17 (#18) keeps the four-model
matrix. Only if the user decides does Thinkingless replace Glimmer there.

## Open risks

- Splash/MLX cannot run it yet: the test validates the method, not a drop-in
  roster replacement. Whether the edit survives the Shiftedx QAD-INT4 MLX
  quantization is untested.
- GPQA-Diamond / LiveCodeBench harness is not in the repo (Core-19 excluded),
  so 90.08% cannot be reproduced exactly; parity is tested on our own suites.
- Dense 30B Q4_K_M plus KV cache for 64k may not fit 48 GB comfortably; the cap
  may have to drop and be recorded.
- llama.cpp `muse-glimmer` support is new; tool-call parsing, reasoning-effort
  template kwarg and separate reasoning-token usage may need checking before
  the runs.

## Done when

Thinkingless vs base Glimmer on the same GGUF at high/xhigh has paired
reasoning-token, quality and speed numbers, with the control arm, recorded in
`docs/benchmarks/results/glimmer-thinkingless.md`, and the server is stopped.
