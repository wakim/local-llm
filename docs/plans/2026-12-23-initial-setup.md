# Plan: initial setup — Glimmer 1.5 on the Mac, controlled from the PC

Status: **[in progress]** — Created 23/12/2026. Phases 1-4 complete on 23/12/2026 (SSH key auth, Splash 1.9.1 serving Muse Glimmer 1.5, baseline TTFT/decode, TTFT optimization). Phase 5 is done for Glimmer except the final config. Phase 6 is partially done. The remaining testing moved to the [model-selection plan](2026-12-24-model-selection.md).

## Goal

Run Muse Glimmer 1.5 30B on the MacBook M4 Max 48 GB with the fastest practical engine, control the Mac from the Windows PC over SSH, consume the API from this PC, and reduce the cold first-token latency (~20 s baseline on a 10.7k prompt) wherever possible.

## Non-goals

- Splitting or distributing a model across PC + Mac (not worthwhile with a 6 GB RTX 4050 Laptop).
- Installing Mistral 5 Flash/Nano locally (server-class memory).
- Running CI or GitHub Actions in this repo (documentation only for now).
- Storing secrets, private keys, or real LAN IPs in this public repo.

## Where

- Local checkout: `C:\Users\wakim\Projects\local-llm`
- Remote: `https://github.com/wakim/local-llm` (public)
- Mac is the inference host; Windows PC is the SSH client and agent host.

## Steps

### Phase 0 — Documentation repository

- [x] Research documentation (hardware, models, engines, benchmarks, guides, ADR, sources)
- [x] Commit and push to GitHub (`wakim/local-llm`, public)
- [x] Verify README links and no sensitive data (checked 2026-12-23: all relative links resolve; only loopback addresses in tracked files)

### Phase 1 — SSH access (PC -> Mac)

- [x] User enables System Settings > General > Sharing > Remote Login on the Mac, for their user
- [x] User sends `<MAC_USER>` and `<MAC_IP>` (never the password); the LAN IP was discovered from the PC by scanning for port 22
- [x] Agent creates a dedicated ed25519 key on the PC (`~/.ssh/id_ed25519_macbook`) and shares the public key / authorization command
- [x] Authorize key on the Mac; add `Host macbook` to `~/.ssh/config`
- [x] Test `ssh macbook` (key-only) and collect facts: macOS 26.7.2 (25G332), arm64, Apple M4 Max, ~896 GB free on `/`, Homebrew not installed
- [x] Set Mac to stay awake on AC (`pmset -c sleep 0`), High Power mode (the user ran the `sudo` on the Mac, 23/12/2026)

Acceptance criteria:

- `ssh macbook "sw_vers"` works without a password from the PC.
- Agent can run read-only commands on the Mac via SSH.

### Phase 2 — Install Splash and Glimmer

- [x] Install Homebrew if missing; install `incoai/tap/splash` (>= 1.9.1) — Homebrew 7.0.22, Splash 1.9.1
- [x] Start `splash serve` with `Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX`, `--reasoning-effort low`, `--persistent-cache`, `--idle-release off`, `--max-memory 28G`
- [x] Wait for model + DFlash2 draft download; confirm `Ready` — context 1,036,177 tokens
- [x] Open SSH tunnel `ssh -N -L 8000:127.0.0.1:8000 macbook`
- [x] Verify `GET /v1/models` and a chat completion from the PC — chat answered in ~1.9 s (109 completion tokens, 73 reasoning) with prefix-cache reuse
- [x] Check memory/thermal state and swap — swap 0 M used, memory pressure normal, thermal pressure Nominal

Acceptance criteria:

- Chat completion works from the PC via tunnel.
- Model runs within memory limits with no swap thrash.

### Phase 3 — Baseline measurements

- [x] Cold TTFT on ~10.7k-token agent prompt, engine version and flags recorded — 22.2 s for 10,389 prompt tokens
- [x] Warm TTFT (2nd/3rd turn same prefix) — 0.24 s
- [x] Restart with persistent cache and measure cached TTFT — 0.29–0.44 s
- [x] Decode tok/s at 4k/32k context — 115 tok/s at 4.7k, 91–99 tok/s at 29.3k
- [x] Peak memory — 20.4–21.0 GB
- [x] Save to `docs/benchmarks/results/ttft-splash.csv`

Acceptance criteria:

- Baseline CSV committed; numbers reproducible with the documented method.

### Phase 4 — TTFT optimization

- [x] Add a prewarm step/script that warms the system prompt + tools prefix after start — `scripts/prewarm.py`; the first real request after prewarm came in at 0.281 s instead of 22.2 s
- [x] Measure lean-prompt variant (4-6k tokens vs 10.7k) — 4,749 tokens: 11.8 s cold; 1,133 tokens: 2.5 s (vs 22.2 s at 10,389)
- [x] Test Splash experimental `SPLASH_GLIMMER_INT8_PREFILL=1` + `--activations auto` if supported; compare TTFT and output quality — no gain: 22.6 s cold vs 22.2 s baseline; the env var does not change the M4 runtime precision, and `--activations auto` also resolves to bf16 throughout on this GPU
- [x] Benchmark oMLX 0.8.9 with `a8_prefill_enabled` on the same prompt (prefill/decode) as alternative — 51.5 s cold TTFT and 58-85 tok/s decode for 10,466 prompt tokens (Splash: 22.2 s, 107-115 tok/s)
- [x] Decide final engine/flags; update ADR 0001 — Splash stays primary; A8 prefill only speeds up M5-series hardware, so no flag change on the M4 Max

Acceptance criteria:

- Cold/warm TTFT documented for each tested config.
- Chosen config has measured improvement and acceptable quality.

### Phase 5 — Tool-calling validation and adoption

- [x] Verify structured `tool_calls` on official Splash (auto and required) — Glimmer 1.5 and Inkling 2 Mini both pass (see `docs/benchmarks/results/agent-tool-calls.md`)
- [x] If failing, evaluate oMLX 0.8.9 with same weights; record result — not needed, Splash passed
- [x] Run 5-10 real coding tasks and record pass/fail + time — 6 own tasks through OpenCode, 15/18 trials passed (see `docs/benchmarks/results/real-tasks.md`)
- [ ] Document final config and how OpenCode/agent on the PC points to `http://127.0.0.1:8000/v1`

Acceptance criteria:

- An agent on the PC successfully uses the Mac endpoint for a real task.
- Results and final decision are committed.

### Phase 6 (optional) — Explore Inkling 2 Mini

Thinking Machines' Apache 2.0 model (~26.4B total / ~3.4B active): strongest published screen grounding (ScreenSpot Pro 76.5) and MCP Atlas tool use (82.7), but well behind Glimmer in code/agent benchmarks (Terminal-Bench 4.1: 5.6 vs 34.9; DeepSWE 1.1: 48.2 vs 74.1). Runs after the Glimmer baseline exists; one model at a time.

- [x] Load `lmstudio-community/Inkling-2-Mini-MLX-4bit` (17.29 GB) on Splash 1.9.1; 586,577-token context with int8 KV. The Strata SQ-20 package (19.4 GB) was not tried.
- [x] Measure with the Phase 3 method: cold/warm TTFT, decode tok/s at 4k/11k/32k, peak memory (18.3-19.3 GB)
- [x] Validate tool calling (`auto` and `required`, plus the tool-result loop) and record it in `agent-tool-calls.md`
- [x] Validate vision/screen grounding (its strongest area) with an image prompt — 15/15 checks (see `docs/benchmarks/results/vision-inkling.md`)
- [ ] Run the same 5-10 coding tasks from Phase 5 and record pass/fail + time — tracked as T16
- [x] Document the outcome in `docs/models/inkling-2-mini.md` and `docs/models/comparison.md`; revisit ADR 0001 only if the role changes

Acceptance criteria:

- Measured numbers for Inkling 2 Mini on this M4 Max saved under `docs/benchmarks/results/` (or a documented decision not to pursue it).
- A clear role decision: primary, secondary (vision/grounding), or rejected.

## Rules

- Never commit keys, tokens, `.dev.vars`, or real IPs; public repo.
- Confirm with the user before installing packages, downloading large files (~19 GB), deleting files, or changing system settings on the Mac.
- `sudo` commands (e.g., `pmset`, `sysctl`) are run by the user in a local Terminal on the Mac, not by the agent.
- One model at a time; keep Mac on AC power while serving.

## Open questions

- ~~Exact macOS version on the Mac~~ — resolved 23/12/2026: macOS 26.7.2 (25G332); updated to macOS 27.3.1 on 23/12/2026.
- ~~Is Homebrew already installed on the Mac? Is disk free >= 40 GB?~~ — resolved 23/12/2026: Homebrew not installed; ~896 GB free.
- The Mac's LAN IP is DHCP-assigned and changed during setup: reserve it on the router or use the Mac's `.local` hostname in `HostName` for a stable `Host macbook`.
- ~~Which client will use the API first~~ — resolved 24/12/2026: OpenCode on the PC.
- Do we want to keep vision enabled or use `--language-only`?

## References

- [SSH access guide](../guides/ssh-access.md)
- [Install Glimmer runbook](../guides/install-glimmer.md)
- [TTFT optimization](../guides/optimize-ttft.md)
- [Benchmark method](../guides/benchmarks.md)
- [ADR 0001 — Splash for Glimmer](../decisions/0001-splash-for-glimmer.md)