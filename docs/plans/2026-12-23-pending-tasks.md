# Pending tasks

Consolidated work as of 2026-12-23 (updated 2026-12-24: benchmark and evaluation tasks cancelled, leaving only T14 to use the Skyfall app), gathered from the [initial setup plan](2026-12-23-initial-setup.md), the [validation guide](../guides/model-validation.md), the [results README](../benchmarks/results/README.md) and the [backlog](../backlog/README.md).

Status values: `todo`, `waiting-user` (needs the user at the Mac or router), `blocked`, `done`, `cancelled`.

On 2026-12-24 the benchmark and evaluation work (T01, T02, T04, T05, T07-T10, T12, T13 and the skyfall card backlog in [#1](https://github.com/wakim/local-llm/issues/1)) was cancelled and its issues closed. The only active task is T14: use the Skyfall app, with no benchmarks.

## Tasks

| ID | Task | Owner | Status | Issue | Blocker / notes |
| --- | --- | --- | --- | --- | --- |
| T01 | Use the Mac endpoint from a coding agent on the PC for one real task | agent | cancelled | [#2](https://github.com/wakim/local-llm/issues/2) | Cancelled 2026-12-24; issue closed. Needs Splash up on the Mac plus the SSH tunnel; last open item in the README status |
| T02 | Create `docs/benchmarks/results/real-tasks.md` and record the first real-task run | agent | cancelled | [#3](https://github.com/wakim/local-llm/issues/3) | Cancelled 2026-12-24; issue closed. After T01; the column set is in the validation guide |
| T03 | Vision/screen-grounding smoke test for Inkling 2 Mini | agent | done | [#4](https://github.com/wakim/local-llm/issues/4) | Done 2026-12-24: 15/15 deterministic checks on a synthetic 1280x720 screenshot; see [vision-inkling.md](../benchmarks/results/vision-inkling.md) |
| T04 | Run the model-validation suite: hard gates first, then ToolCall-15, coding-agent-bench and local-agent-evals | agent | cancelled | [#5](https://github.com/wakim/local-llm/issues/5) | Cancelled 2026-12-24; issue closed. The suite is documented but has never run; needs a clean commit and the Mac serving one model |
| T05 | Compare Puli and Glimmer on the same prompts for answer quality | agent | cancelled | [#6](https://github.com/wakim/local-llm/issues/6) | Cancelled 2026-12-24; issue closed. Needs Splash up for Glimmer and the MLX runner for Puli |
| T06 | Set the Mac to stay awake on AC and High Power mode (`pmset -c sleep 0`) | user | done | [#7](https://github.com/wakim/local-llm/issues/7) | Done 2026-12-23, confirmed by the user |
| T07 | Verify and run the skyfall backlog cards (SKY-001 to SKY-006) | agent | cancelled | [#8](https://github.com/wakim/local-llm/issues/8) | Cancelled 2026-12-24; issue closed. macOS 27.3.1 is in place (23/12/2026); still needs a Swift 6.4+ toolchain, to confirm after the update |
| T08 | Evaluate GLM-5.4 Uncensored GSQ-RCO IQ1_M (AtomicChat, 185 GB) on the Mac | agent | cancelled | [#9](https://github.com/wakim/local-llm/issues/9) | Cancelled 2026-12-24; issue closed. [Model card](../models/glm-5.4-uncensored.md); 743B text-only MoE, 185 GB across 5 GGUF shards. Blocked on llama.cpp GLM Loop support (PR #35707) or Atomic Chat support; needs heavy SSD offload on the 48 GB Mac and upstream has only verified 8x 40 GB A100s |
| T09 | Test Nemotron-Labs Cascade-3 30B-A3B (MLX 4-bit) on the Mac | agent | cancelled | [#10](https://github.com/wakim/local-llm/issues/10) | Cancelled 2026-12-24; issue closed. [Model card](../models/nemotron-cascade-3.md); 17.78 GB; tool calling, TTFT, decode and peak memory. Splash/oMLX support unverified |
| T10 | Prewarm Splash with the real coding agent's system prompt and tools | agent | cancelled | [#11](https://github.com/wakim/local-llm/issues/11) | Cancelled 2026-12-24; issue closed. `scripts/prewarm.py` sends the synthetic benchmark prompt, so a real agent request should not hit that cache. Done when the first real request is a prefix-cache hit |
| T11 | Measure Muse Glimmer 1.5 TTFT, decode and peak memory at 64k, 128k and 400k | agent | done | [#12](https://github.com/wakim/local-llm/issues/12) | Done 2026-12-24: ~10k re-baseline on macOS 27.3.1 (22.2 s cold) plus 64k/128k/400k (cold 163.5 s / 464.1 s / 2,364.8 s; peak 20.9 / 21.3 / 23.1 GB); see `ttft-splash.csv` and the results README |
| T12 | Benchmark Qwen4-35B-A3B on the Mac | agent | cancelled | [#13](https://github.com/wakim/local-llm/issues/13) | Cancelled 2026-12-24; issue closed. [Model card](../models/qwen4-35b-a3b.md); community prefill ~1,400 tok/s is not measured here. Same prompts as Glimmer, plus a tool-calling check |
| T13 | Retest Glimmer on Strata | agent | cancelled | [#14](https://github.com/wakim/local-llm/issues/14) | Cancelled 2026-12-24; issue closed. [Engine notes](../engines/strata.md); the metallib failure was seen on macOS 26.x and the Mac is now on 27.3.1, so it may start. Not yet confirmed |
| T14 | Install and use the Skyfall app on the Mac, no benchmarks | agent | todo | [#15](https://github.com/wakim/local-llm/issues/15) | Local-first computer-use agent on the Apple Neural Engine (Gemma 4 E2B via LiteRT-LM + Apple Core AI, ~3.2 GB model). Needs Apple silicon, macOS 27+ (Mac is on 27.3.1), Accessibility and Screen Recording permissions. Alpha; keep preview mode |

## Done recently

- Inkling 2 Mini vision/screen-grounding smoke test: 15/15 deterministic checks on a synthetic screenshot (OCR, sidebar selection, checkbox state, pixel grounding); see [vision-inkling.md](../benchmarks/results/vision-inkling.md).
- Muse Glimmer 1.5 long-context benchmarks on macOS 27.3.1: re-ran the ~10k baseline and measured 64k, 128k and 400k prompt tokens on Splash 1.9.1; see [results README](../benchmarks/results/README.md).
- Tool-calling smoke tests for Splash 1.9.1 + Muse Glimmer 1.5 and Inkling 2 Mini (`auto`, `required`, tool-result loop, no-tool restraint): see [agent-tool-calls.md](../benchmarks/results/agent-tool-calls.md).
- Puli draft and 21k-context measurements on the M4 Max: see [puli-local.md](../benchmarks/results/puli-local.md).
- README links and sensitive-data check for Phase 0 of the setup plan.
