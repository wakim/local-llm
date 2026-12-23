# oMLX

macOS-native MLX inference server by `jundot`: https://github.com/jundot/omlx (Apache 2.0, 25k+ stars as of Dec 2026).

## Strengths

- Easy macOS app (.dmg, signed/notarized) plus Homebrew/CLI; reads standard Hugging Face cache and LM Studio folders.
- OpenAI-compatible API on `localhost:8000`; integrations for OpenClaw, OpenCode, Codex, Hermes Agent, Copilot, Claude Code, etc.
- Smart caching, SSD KV cache, DFlash/MTP draft support, FastAPI/vLLM-style serving; supports broad MLX model set.
- Works on macOS 15+ (Sequoia), Apple Silicon M1-M5, Python 3.11-3.13.
- Newer releases improve Glimmer prefill/decode: see below.

## Install

- App: download DMG from Releases (macOS 26/27 and macOS 15 Sequoia builds available for 0.8.9), drag to Applications; app installs `~/.omlx/bin/omlx` CLI shim.
- Homebrew:

~~~bash
brew tap jundot/omlx https://github.com/jundot/omlx
brew install jundot/omlx/omlx              # without native custom kernels
brew install jundot/omlx/omlx --with-custom-kernel  # with native kernels (needs full Xcode)
brew update && brew upgrade omlx
omlx start                                  # background service
~~~

- From source: clone repo, `make install` or `make install-no-kernels`; optional MCP: `/opt/homebrew/opt/omlx/libexec/bin/pip install mcp`.
- Server at `http://localhost:8000`; CLI `omlx serve --model-dir ~/models`.

## Versions relevant to Muse Glimmer 1.5

- **0.8.7** minimum for the Shiftedx Glimmer settings (`model_settings.json` with DFlash draft, sampling, reasoning effort). On M4 Max 64 GB with DFlash2 block 8: **66 tok/s avg / 251 tok/s prefill / 43.3 s** TTFT on 10.7k prompt. Settings that matter: 4-bit drafter > 8-bit > BF16; block 8 > 6 > 16.
- **0.8.9** (released 2026-12-23):
  - **Prefill Accelerator V2**: prefill 1.9x faster with the same 10 GB GPU via a helper machine. Muse Glimmer 1.5: 59k prompt **416 -> 1,297 tok/s** (+212%) with RTX A6000 as a 24 GB card; **1,082 tok/s** (+160%) with an M5 Max 128 GB helper. Layer streaming supported on Qwen3.8 Flash-Next, Qwen3.8 27B, GLM-5.3, MiniMax M3, Muse Glimmer 1.5; NVIDIA helpers need helper version 0.1.11; helper Mac needs INT8 Activation Prefill and Float16 Activations off; setup requires Distributed Inference + pairing in Cluster tab + Prefill Accelerator checks (SSH/link/version/GPU memory/free disk/power). Not useful with our 6 GB RTX 4050 Laptop (needs a 10 GB+ GPU or second Mac).
  - Glimmer and Qwen4 decode faster, especially with multiple requests; long sessions need less memory.
- **A8 prefill for Glimmer** (PR #6672, merged before 0.8.9): `a8_prefill_enabled` makes Muse Glimmer prefill **34-54% faster on M5 Max**; decode unchanged. QAD checkpoints ship W4A8 so existing QxA8 kernels apply. Measured on M5 Max:

  | Prompt | INT4 gs64 off | on | oQ4e off | on |
  | ---: | ---: | ---: | ---: | ---: |
  | 2K | 1,036 | 1,475 (+42%) | 880 | 1,290 (+47%) |
  | 8K | 754 | 1,159 (+54%) | 721 | 1,090 (+51%) |
  | 16K | 656 | 890 (+36%) | 638 | 937 (+47%) |
  | 32K | 544 | 740 (+36%) | 542 | 724 (+34%) |

  M4 Max numbers are not published — benchmark locally before choosing.
- **0.8.9 Prefill Accelerator guide**: `docs/experimental/prefill-accelerator.md`. Model stays on the main Mac; helper runs first layers of long prompts and returns per-layer cache; decoding, KV cache, prefix cache and API unchanged.

## Running Glimmer on oMLX

- Download an MLX build: Shiftedx `Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX` (recommended, used in benchmarks) or `mlx-community/Muse-Glimmer-1.5-30B-MLX-4bit`.
- Model settings JSON example (Shiftedx model card):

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

- Also supports other providers' builds: Meta BF16/INT4/NVFP4, mlx-community MLX 4-bit, Unsloth GGUF via Splash backend (docs/Splash.md), plus alternative compressed MLX builds (discussion #6805: trellis-coded 7.5-12.7 GB with Trust Remote Code enabled).

## Measured on this M4 Max (2026-12-23)

oMLX 0.8.9 headless (`omlx serve --model-dir`), Shiftedx Glimmer MLX 4-bit, `a8_prefill_enabled` on, DFlash2 block 8, reasoning effort low: **51.5 s** cold TTFT for a 10,466-token agent prompt (~203 tok/s prefill), 0.33-0.54 s warm, 58-85 tok/s decode. Splash 1.9.1 on the same prompt: **22.2 s**, 107-115 tok/s decode. A8 prefill is documented as an M5-series speed-up, so it does not help this M4.

## Cautions

- Do not run **Qwen4-35B-A3B** in oMLX on macOS 15 (crash bug issue #6367, reported on M4 Max); measurement environment was macOS 27.2.1.
- For Qwen4 on oMLX enable **SSD N-gram Offload** to stay around ~27 GB instead of 34-36 GB.