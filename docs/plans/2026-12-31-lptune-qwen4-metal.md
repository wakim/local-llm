# Experiment: LPTune on Qwen4-35B-A3B via a Metal/CPU port of the llama.cpp integration (T30)

Task T30 ([#32](https://github.com/wakim/local-llm/issues/32)), opened 2026-12-31.
Status 2026-12-31: **planned, not started** (user chose the Metal port front over a
rented NVIDIA GPU at task opening). Runtime source: Qwen4 UD-Q3_K_XL GGUF from T21
in `~/llm/models/qwen4-ud35/` on llama.cpp b13806.

This is **outside the model-selection round**. T19/ADR 0002 keep Muse Glimmer
1.5 30B on Splash as the primary OpenCode backend; T21 keeps Splash's MLX Qwen4
build as the Qwen4 baseline. A successful port only improves the llama.cpp/GGUF
route (T21).

Source: [Simon Villani on X, 2026-12-31](https://x.com/villanicode/status/2138435828808593872)
(follow-ups in the same thread and quoted summaries). Paper: LatentPort,
<https://arxiv.org/abs/2609.25053>.

- Repo (Apache-2.0): <https://github.com/LatentPort/latentport>
- Docs: <https://github.com/LatentPort/latentport/blob/main/docs/lptune/README.md>
- Adapter: <https://huggingface.co/latentport/LPTune-Qwen4-35b-Efficient>
  (`config.json` 1029 B, `lptune.safetensors` 63,406,368 B; Apache-2.0)
- llama.cpp integration source: `integrations/llama.cpp` (patch pinned to
  upstream commit `80d05b1e6341d6b2c40833417e9b9ce9ea82d3b7`)
- Release tag reviewed 2026-12-31: `lptune-v1.4.4` (1.5.0b1 preview adds
  speculative decoding support; not required here)

## Why

LPTune is a 63 MB learned **state edit** for Qwen4: after the model samples its
first response token, the adapter makes one adjustment to the live recurrent
memory (the Gated DeltaNet state) in the 30 Gated DeltaNet layers, then the
model generates the rest with its original weights. Prompt and weights are
untouched; attention KV and convolution history are left alone. It claims fewer
output tokens and less coding wall time at roughly equal pass rate — it does
**not** claim more capability.

That matters to us because Qwen4 is our speed/long-context route (T17) and its
blocker in the roster is quality (6/18 own real tasks, composite 46.63), not
raw speed; on the GGUF route (T21) Qwen4 is already ~1.7–2.5x slower prefill
and ~2x slower decode than Splash, so a cut in output tokens would buy back
some of that. Sibling experiment: T23 (Thinkingless LoRA on Glimmer) also
targeted token reduction at parity — same family of "spend fewer tokens"
experiments, different mechanism.

## Claims to test

From the adapter card, project README and the thread (2026-12-30/31):

| Setting | Claim |
| --- | --- |
| 100 matched coding evaluations, 28 GitHub issues, High effort, llama.cpp Q4_K_M, 1× L40S, strength 1.0 | **−37.0% output tokens** total (including failures), **64 passes vs 63** native; wall time 4 h 03 m → 2 h 21 m (−42.1%) |
| SWE-bench Pro V2 HARD-51, High effort, 51 issues, 1 run each | **36 solved vs 41** native; −20.4% output tokens overall, −9.3% per solved task; beat Swift on solved/tokens (Swift fewest total tokens) |
| Edit cost | median 0.255 ms per edit function call on L40S (edit only, excludes prefill/decode) |

Caveats: the Qwen3.8-27B adapter's 42.1% "fewer output tokens per solved task"
figure is a **different model and adapter** (47 selected pairs where both
passed), not Qwen4; the "42.1%" in the Qwen4 tweet is time, the Qwen4 token
figure is 37.0%. The SWE-bench Pro run shows a slight **pass-count drop** on a
hard benchmark. Vendor numbers are self-reported.

## How the edit works (from `integrations/llama.cpp` 1.4.4)

- 30 Gated DeltaNet layers of the 40-layer model (`i % 4 != 3`), 32 heads,
  d_k = d_v = 128, FP32 contiguous recurrent state per layer, `ne[0] = 32·128·128`
  = 524,288 (16,777,216 floats total across 30 layers).
- Adapter tensor layout: bias `b` per (layer, head, v, k) plus gain `g` per
  (layer, head, k); 30·32·128·(128+1) = 15,851,520 floats. `lptune.cpp`
  reorders HF files into llama.cpp's head-interleaved layout
  (`grouped = (l·heads + (h%16)·(heads/16) + h/16)·128 + k`) — reuse verbatim.
- Kernel: for each key k in a head, `rms = sqrt(mean_v(S[k,v]^2) + 1e-12)`;
  `S[k,v] += 0.07 · strength · (b + g · S[k,v] / rms)`. Total `scale = 0.07 ·
  strength`; strength 0 bypasses. Applied once per continuing assistant
  response, right after the first non-EOG sampled token.
- Server rules from the integration: one GPU, **one slot** (`-np 1`), no
  speculative decoding / LoRA / context shift / state restore, prompt-cache
  checkpoints limited to 4 and never reused past the generated tail (the native
  recovery keeps clean prefill checkpoints; the edited decode state belongs to
  the current request only). Requires hybrid memory with one sequence, no
  rollback/replay. Adapter file SHA-256 is verified at load
  (`lptune.safetensors` `8614f0cfdfc876b8bc3d4d9bb8e64223b96bce10ad52cf31ecadc74b2280c6b8`,
  `config.json`/`lptune.json` `314cc44fb2488398b748f3ed39b0fedf724af279f1cab84664f9bae8fc63068c`).

## Feasibility on the M4 Max (48 GB, macOS 27.3.1)

- Upstream support is **NVIDIA CUDA only**: llama.cpp integration builds with
  CUDA 13 (`lptune.cu`, `enable_language(CUDA)`), checks the 30 FP32 SSM
  tensors are non-host device buffers, and rejects non-CUDA pointers. Windows
  x64 SM120 / Linux x64 Ada+ only; vLLM is Linux/Docker; Basalt needs SM120.
  Splash 1.9.1 (MLX), oMLX and Strata 0.2.48 cannot load it.
- The port target is llama.cpp **Metal** on Apple Silicon: the recurrent states
  are F32 Metal buffers in unified memory. A host-side CPU loop over
  `r->s_l` after `llama_synchronize()` is the first attempt (15.8 M floats per
  response; expect tens of ms, log `edit_ms`). Fallbacks: a small Metal compute
  kernel on the same buffers, or CPU-only build (too slow at 35B; not planned).
- The integration patch is tied to pinned upstream commit `80d05b1` (CUDA
  CMake + `server-context.cpp` hooks). Build that commit with Metal and a
  CUDA-free fork of `lptune.cpp`/`lptune.cu`; if the pinned commit cannot run
  our UD-Q3_K_XL GGUF, rebase the same hooks onto b13806. Never overwrite
  `~/llm/bin/llama-b13806`.
- Hashing on macOS: the upstream `verify()` uses OpenSSL 3 EVP on non-Windows;
  replace with CommonCrypto `CC_SHA256` (in the macOS SDK) or a vendored
  SHA-256 so no Homebrew OpenSSL is needed.
- The CUDA-only IQ4_NL getrows tweak in `patch.py` is for CUDA PLE tables; it
  is not needed on Metal (T21 already ran UD-Q3_K_XL on Metal).

## Pre-declared settings (before any run)

- **Build/quant:** forked llama.cpp at upstream `80d05b1` (or b13806 rebase if
  forced), Metal, macOS arm64, in `~/llm/bin/llama-b13806-lptune/`; Qwen4
  `unsloth/Qwen4-35B-A3B-GGUF` `UD-Q3_K_XL` (T21 files, 30.88 GB, already on
  disk). Adapter `latentport/LPTune-Qwen4-35b-Efficient` v1.4.4 files (63 MB,
  confirm before download).
- **Server flags (same as T21/T26):** `-c 196608 -ctk q8_0 -ctv q8_0 -fa on
  --jinja --reasoning-effort low --reasoning-format deepseek --temp 1.0
  --top-p 0.95 --top-k 20 --min-p 0.0 --repeat-penalty 1.0 --presence-penalty
  0.0 --seed 42 -np 1 --metrics`; no MTP/DFlash draft (LPTune forbids
  speculation). Screening adds `--mmproj` + `-c 131072` if vision step is kept.
- **Arms:** control = same patched binary without `--lptune` (plus a
  `--lptune-strength 0` bypass sanity check); treatment = `--lptune
  --lptune-strength 1.0`. Optional exploratory 0.5 only after the primary
  arms, never substituted for 1.0.
- **Primary paired test:** own real tasks, all 6 fixtures × 3 trials through
  OpenCode on the PC via the tunnel (`scripts/run_real_tasks.py --model
  qwen4-ud35 --trials 3 ...`, 900 s limit, flags as T21), control vs treatment.
  Metrics per trial: passes, wall time, total generated tokens = completion
  tokens including reasoning (reasoning tracked separately), timeouts.
- **Secondary:** T26 screening battery on the treatment
  (`scripts/run_screening.py --slug qwen4-lptune --model qwen4-ud35 --engine
  llama.cpp --engine-version b13806+lptune ... --think true`): gates 8k/32k,
  ToolCall-15, LAE runner/briefing/shuffle, TTFT 1k/5k/10k/30k, RT-01/03/05
  ×1, vision; plus `edit_ms` per response and RSS.
- **Decision rule (pre-declared, do not lower after seeing results):**
  **supported** if, on the 18 paired real-task trials, mean total generated
  tokens fall **≥ 25%** vs control **and** pass count is **at least baseline
  − 1 trial** (≥ control − 1 of 18) **and** no new timeout or tool-call/grammar
  breakage appears and TC15 stays ≥ 93/100 and the 13 functional gates pass.
  **Not supported** otherwise. Report the T23-style per-task breakdown, not
  just totals. Any result only applies to the llama.cpp/GGUF route; Splash
  Qwen4 remains unchanged.

## Steps

- [ ] Confirm execution window with the user: Mac on/awake, port 8000 free and
      no other model running (the T29 re-screen on 2027-01-01 shares the Mac —
      check `lsof -iTCP:8000` and `pgrep -fl 'strata|splash|llama-server|omlx'`),
      check `~/llm/bin/llama-b13806` and `~/llm/models/qwen4-ud35/` exist,
      cmake/ninja/Xcode CLT present, disk space.
- [ ] Fetch `latentport/latentport` at tag `lptune-v1.4.4`; read
      `integrations/llama.cpp/{patch.py,lptune.cpp,lptune.cu,lptune.h}`; fetch the
      adapter's `config.json` + `lptune.safetensors` (63 MB) to the cache dir
      `~/.cache/latentport/lptune/<sha>/` and verify both SHA-256.
- [ ] Build the forked patch on macOS: copy `lptune.cpp`/`lptune.h`, replace
      CUDA upload/edit with host-side `std::vector<float>` + CPU `edit()` loop
      (same kernel math and layout reorder), swap OpenSSL for CommonCrypto,
      drop the CUDA CMake bits and the CUDA-only getrows tweak; apply the
      server hooks (first-token apply, checkpoint isolation, one slot) to
      pinned commit `80d05b1` (or rebase onto b13806); build Metal arm64.
- [ ] Equivalence sanity: at fixed seed/prompt, `--lptune-strength 0` matches
      stock b13806 (same output/token counts); `--lptune` logs
      `applied slot=0 layers=30 edit_ms=...`; two turns in one conversation
      restore a clean checkpoint and re-apply once, not cumulatively.
- [ ] Smoke: `/v1/models`, chat, tool call, `reasoning_effort low` honored;
      record RSS, `edit_ms` distribution and the exact server flags.
- [ ] Paired primary test: 18 trials control vs 18 trials treatment on the same
      probe/port; stop the server between arms only if needed (keep the cache
      behavior identical); save JSONL under `scratch/lptune-qwen4/`.
- [ ] Screening battery on the treatment (all steps; `--slug qwen4-lptune`);
      compare against T26 `screening-qwen4-ud35.md`.
- [ ] Apply the pre-declared rule; write
      `docs/benchmarks/results/lptune-qwen4-metal.md` (claims vs measured,
      token/time/pass tables, port notes, edit_ms, risks); update
      `docs/models/qwen4-35b-a3b.md`, `docs/engines/comparison.md`,
      pending tasks; stop server and tunnel; close #32.
- [ ] If **supported** (user decides the time): hard gates including needle
      128k, TTFT 64k/128k/400k, coding-agent-bench x 3, and record the route as
      optional T21 optimization — never as a Splash replacement.

## Raw commands (draft; adjust to actual paths)

```bash
# on the Mac (build)
git clone --branch lptune-v1.4.4 --depth 1 https://github.com/LatentPort/latentport ~/llm/src/latentport
# fetch + patch pinned llama.cpp tarball into ~/llm/src/llama-lptune, build with Metal
cmake -S ~/llm/src/llama-lptune -B ~/llm/src/llama-lptune/build -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DGGML_METAL=ON -DLLAMA_BUILD_SERVER=ON
cmake --build ~/llm/src/llama-lptune/build --target llama-server -j
# serve with the LPTune flag (add --lptune-strength 0 for the bypass arm)
~/llm/src/llama-lptune/build/bin/llama-server -m ~/llm/models/qwen4-ud35/<shard1>.gguf \
  -a qwen4-ud35 -c 196608 -ctk q8_0 -ctv q8_0 -fa on --jinja -np 1 \
  --reasoning-effort low --reasoning-format deepseek --temp 1.0 --top-p 0.95 \
  --top-k 20 --min-p 0.0 --repeat-penalty 1.0 --presence-penalty 0.0 --seed 42 \
  --metrics --lptune > ~/llm/qwen4-lptune.log 2>&1 &
# on the PC
python scripts/run_real_tasks.py --model qwen4-ud35 --trials 3 --log scratch/lptune-qwen4/real-tasks-treatment.jsonl
python scripts/run_screening.py --slug qwen4-lptune --model qwen4-ud35 \
  --engine llama.cpp --engine-version "b13806+lptune" --quant "UD-Q3_K_XL" \
  --flags "<exact server flags>" --think true
```

## Open risks

- **Patch drift:** the server hooks patch exact strings in `server-context.cpp`
  of commit `80d05b1`; if our GGUF needs b13806 features (e.g. Qwen4 fixes),
  the rebase could be non-trivial. Timebox the port; if it stalls, report the
  blocker and close as not executed rather than falling back to a cloud GPU
  without asking the user.
- **Metal state visibility:** CPU writes to the F32 recurrent Metal buffers
  must be visible to the next decode graph (shared unified memory + sync). If
  outputs are corrupted, move the edit into a Metal compute kernel; if still
  broken, stop and document.
- **CPU edit latency:** 15.8 M floats per response on the CPU; tens of ms is
  fine next to multi-second generations, but measure and report `edit_ms`.
- **Prompt-cache semantics:** the integration's guarded checkpoints and
  "never reuse a generated tail" change token reuse; the paired comparison
  must keep both arms on the same harness to avoid cache-artifact bias (report
  cached-token counts).
- **Quality risk:** SWE-bench Pro showed 36 vs 41 solved at High effort; our
  pre-declared pass floor (baseline − 1/18) is what protects the verdict.
  Output-token savings at `low` effort are unverified for us (the 100-eval
  panel used High), and T21/T26 run `--reasoning-effort low`.
- **Bounded upside:** Splash MLX Qwen4 (T17) does not get LPTune; the port
  only improves the GGUF llama.cpp route that T21 already found slower than
  Splash. Even a supported result leaves ADR 0002 and the roster unchanged.
- **Sharing the Mac:** the T29 re-screen and other sessions use port 8000;
  coordinate and never run two models at once.

## Done when

The forked llama.cpp builds and serves Qwen4 UD-Q3_K_XL with LPTune on the Mac,
the pre-declared paired real-task comparison and screening battery have run,
`docs/benchmarks/results/lptune-qwen4-metal.md` states the verdict against the
pre-declared rule, docs and pending tasks are updated, and the server and
tunnel are stopped.
