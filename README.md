# local-llm

Personal lab notes, model research, engine comparisons, and runbooks for running local LLMs on my own hardware.

## Current goal

Run **Muse Glimmer 1.5 30B** on the MacBook (primary inference server), control and consume it from the Windows PC over SSH, and keep time-to-first-token (TTFT) low.

## Hardware

| Machine | Specs | Role |
| --- | --- | --- |
| MacBook Pro 16" | Apple M4 Max, 48 GB unified memory, 1 TB SSD, macOS 27.3.1 | Inference server |
| Windows PC | 32 GB RAM, NVIDIA RTX 4050 Laptop (6 GB VRAM) | Daily driver, agent host, SSH client / control plane |

## Status (2026-12-24)

- [x] Model, engine, quantization, and benchmark research
- [x] Repository scaffold and documentation
- [x] Enable Remote Login on the Mac and configure SSH key from the PC
- [x] Install Splash 1.9.1+ and Muse Glimmer 1.5 on the Mac
- [x] Measure cold/warm TTFT and decode speed on the M4 Max
- [x] Optimize TTFT (prewarm, lean prompts, oMLX and int8-prefill comparison)
- [x] Validate tool calling (`auto` and `required`) on Splash for Muse Glimmer 1.5 and Inkling 2 Mini ([notes](docs/benchmarks/results/agent-tool-calls.md))
- [ ] Use the Mac endpoint from a coding agent on the PC for a real task
- [x] Run Loyal Puli 30B (ternary, 6.5 GiB) on the Mac and record measurements in [docs/benchmarks/results/puli-local.md](docs/benchmarks/results/puli-local.md)
- [x] Benchmark Inkling 2 Mini on Splash (TTFT/decode at 4k/11k/32k) and record it in [docs/benchmarks/results/ttft-inkling.csv](docs/benchmarks/results/ttft-inkling.csv)
- [x] Benchmark Muse Glimmer 1.5 long context on Splash (64k/128k/400k prompt tokens) after the macOS 27.3.1 update and record it in [docs/benchmarks/results/README.md](docs/benchmarks/results/README.md) and [ttft-splash.csv](docs/benchmarks/results/ttft-splash.csv)
- [x] Vision/screen-grounding smoke test for Inkling 2 Mini: 15/15 deterministic checks passed ([notes](docs/benchmarks/results/vision-inkling.md))
- [x] Hard gates for Muse Glimmer 1.5 and Inkling 2 Mini: 14/14 deterministic checks each ([notes](docs/benchmarks/results/hard-gates.md))

## Repository map

| Path | Contents |
| --- | --- |
| `docs/hardware/` | Machine specs, roles, memory limits, power settings |
| `docs/models/` | Model cards, quantizations, sampling, memory and speed notes |
| `docs/engines/` | Splash, oMLX, Strata, llama.cpp and MTPLX notes |
| `docs/guides/` | SSH access, Glimmer install runbook, TTFT optimization, benchmark method |
| `docs/benchmarks/` | Published benchmark tables and our own measured results |
| `docs/plans/` | Phased execution plans |
| `docs/decisions/` | Architecture Decision Records (ADRs) |
| `docs/backlog/` | Real coding-task backlog for deterministic model evaluation (cards with prompt + hidden-test oracle) |
| `scripts/` | Helper scripts (install, prewarm, benchmark) to be added |
| `docs/sources.md` | Consolidated list of sources |

## Recommended setup at a glance

- **Engine:** [Splash](docs/engines/splash.md) (official `incoai/tap/splash`, 1.9.1+)
- **Model:** `Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX` (MLX 4-bit QAD repack, ~18.6 GB)
- **Sampling:** temperature `1.0`, top-p `0.95`, top-k `64`
- **Reasoning effort:** `low` for daily use (saves ~5x tokens), `high`/`xhigh` for long-horizon agent work
- **Fallback engine:** [oMLX](docs/engines/omlx.md) 0.8.9+ (also test `a8_prefill_enabled` for faster prefill)
- **Access from PC:** SSH key authentication; forward the Mac's API port over SSH (`ssh -N -L 8000:127.0.0.1:8000 macbook`) so the Mac never exposes the API directly to the LAN

Start here: [Initial setup plan](docs/plans/2026-12-23-initial-setup.md) and [Install Glimmer runbook](docs/guides/install-glimmer.md). Model validation criteria: [docs/guides/model-validation.md](docs/guides/model-validation.md).

## Notes

- All repository documentation is written in English on purpose.
- All tests and benchmarks in this repository run on the Mac, never on the Windows PC; the PC is only the SSH control plane.
- Estimates and community numbers are labelled as such; only measurements saved under `docs/benchmarks/results/` are from this hardware.
- No secrets, private keys, or real LAN IPs belong in this public repository. SSH examples use the alias `macbook` and placeholders such as `<MAC_USER>` and `<MAC_IP>`.