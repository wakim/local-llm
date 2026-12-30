# T28 - Run MiniCPM-o 5.5 on the Mac with CPM-o Desktop on the Windows PC

**Status 2026-12-30: CANCELLED at the user's request.** CPM-o Desktop
0.2.75 and MiniCPM-o 5.5 Q4_K_M were installed on the Mac (app + ~43 GB
weights/cache) and the CPM-o Desktop harness on Windows, the Mac gateway
reached ready and the WS handshake worked through the SSH tunnel, but no
voice/action/delegation smoke tests ran (CPM-o Desktop requires a separate
background task model in onboarding). Everything was uninstalled and the
tunnel stopped: apps, `~/.cpm-harness`, the Mac weight/build cache and the
Windows installer were removed. No results report; issue #30 closed as
cancelled.

Issue: https://github.com/wakim/local-llm/issues/30 (T28), opened 2026-12-30.
Outside the model-selection round: T19/ADR 0002 keep Muse Glimmer 1.5 30B on
Splash as the primary coding backend. This is a desktop-agent spike: use
MiniCPM-o 5.5 as the real-time voice/video front-end while the harness and the
actions live on the Windows PC.

## Why

On 2026-12-29/30 OpenBMB released **MiniCPM-o 5.5**, a 35B-A3B MoE
omni-modal full-duplex model (listens, watches, speaks, calls tools, barge-in),
and **CPM-o Desktop**, an Apache 2.0 desktop harness that splits a foreground
voice model from a background task model and can delegate to local CLI agents
(Claude Code, Codex, OpenCode, ...) over ACP and MCP. No MLX/Splash support yet;
it runs on llama.cpp / llama.cpp-omni / vLLM-Omni / SGLang-Omni and, locally on
Apple Silicon, via the app's Q4_K_M deploy (about 23 GiB of weights+components,
32 GB unified memory recommended, so the 48 GB M4 Max fits; the RTX 4050 6 GB
does not).

Goal of this task: prove the split setup works in our topology:

```
Windows PC                                   Mac (M4 Max)
CPM-o Desktop harness (Node/WebView)          MiniCPM-o 5.5 Q4_K_M
  mic / camera / screen (local)               gateway ws://127.0.0.1:8066
  background task model (cloud or Glimmer)
  tools, MCP, Claude Code / Codex / OpenCode
  actions execute on Windows
        ^  ssh -N -L 8066:127.0.0.1:8066 macbook
        +-------------------------------------
```

## Pre-declared choices

- **Model**: MiniCPM-o 5.5 Q4_K_M (official GGUF, ~21 GB main model + ~3.5 GB
  audio/vision/tts/token2wav components, ~23 GiB total; allow 50 GiB for first
  install). Run on the Mac with the CPM-o Desktop local deploy (pinned Metal
  engine, loopback engine port 19095, WS gateway port 8066) as the primary
  path. Fallback: `llama.cpp-omni` manual build following the OpenBMB
  deployment guide and the app's `docs/local-o55.md`.
- **Harness**: CPM-o Desktop Windows x64 installer (experimental, unsigned;
  WebView2 required). Data lives in `%USERPROFILE%\.cpm-harness`.
- **Transport**: SSH local forward for 8066 and, if the background model is
  Glimmer, 8000 (existing pattern in `docs/guides/ssh-access.md`); never
  expose the Mac gateway to the LAN.
- **Foreground endpoint on Windows**: provider MiniCPM-o, dialect
  `semantic-v5`, `backendWsUrl: ws://127.0.0.1:8066/v1/realtime`, same
  reference audio/voice prompt and token (if any) as the Mac deploy. If the
  Mac gateway needs a reference-audio file, copy the file to the Windows side
  or point the setting at it; record the exact path.
- **Background task model on Windows**: choose with the user between
  (a) Muse Glimmer 1.5 on Splash via tunnel `ws/http://127.0.0.1:8000` as an
  OpenAI-compatible custom endpoint (keeps everything local), or (b) a cloud
  OpenAI-compatible model (fastest to set up, costs money). Record the choice,
  endpoint and model id in the report.
- **ASR (transcript/history)**: local ASR only covers zh/en/yue/ja/ko and
  mis-transcribes Portuguese; configure `asr.provider=remote` (OpenAI-compatible
  or custom-http) with `language: pt`, or accept missing transcripts for the
  first smoke test and record the limitation. The voice model itself receives
  the audio directly, so the smoke test is still valid.
- **No secrets in git**: tokens/keys stay in Settings or environment variables,
  never in docs, logs or committed artifacts.

## Plan

1. **Mac deploy (user-driven or via SSH).** Install CPM-o Desktop on the Mac
   (or build from source), open Settings - Models and endpoints - Local
   MiniCPM-o 5.5 Q4_K_M - Deploy and use, wait for Ready
   (`GET /api/v1/local/o55` phase `ready`). Verify the gateway answers on
   `127.0.0.1:8066` and the engine on `127.0.0.1:19095`. Record app version,
   engine build, model files, disk and memory use (peak RSS if observable).
   Confirm Glimmer is not running at the same time if memory pressure is high;
   document concurrent-memory behavior.
2. **Tunnel.** `ssh -N -L 8066:127.0.0.1:8066 macbook` (optionally
   `-L 8000:127.0.0.1:8000`). Confirm from the PC that the WS handshake
   reaches the Mac gateway (the app's Test connection only handshakes).
3. **PC install and configuration.** Install the Windows CPM-o Desktop
   (accept SmartScreen; experimental build), add the foreground model with the
   SSH-tunnel URL and `semantic-v5`, add the background task model, enable
   voice and tool calling, configure permissions/allowlist and a workspace.
   Record versions and any Windows-specific degrade notices shown by the app.
4. **Smoke test A - voice in pt-BR.** Start a session, speak in Portuguese,
   check barge-in (interrupt mid-answer), check the model understands and
   replies in Portuguese with acceptable latency. Measure
   end-of-speech -> first audio and interruption -> silence/answer, several
   trials, on the PC (wired/Wi-Fi noted).
5. **Smoke test B - actions on Windows.** Ask for a harmless local action
   that proves execution side (e.g. create/edit a file in a workspace, run an
   allowlisted command, list/read a file, open an app). Confirm the file/process
   appears on the Windows filesystem, not on the Mac. Test a denied/approval
   action card once.
6. **Smoke test C - delegation.** Wire one CLI agent (OpenCode or Codex/Claude
   Code installed on the PC), ask the foreground to delegate a small coding or
   research task in a demo workspace, confirm the task card, progress, spoken
   summary on completion, and cancellation by voice ("stop").
7. **Smoke test D - screen/camera (conditional).** Try in-app screen sharing
   and camera on Windows; if the experimental Windows WebView cannot share the
   screen, record it and test the browser client ("Open in browser") or skip
   with an explicit n/a. Do not involve LivePilot CUA (macOS only).
8. **Latency/bandwidth notes.** Record rough network usage of audio-only vs
   audio+video over the tunnel and whether tool calling is slower than real
   time (documented possibility); note whether SSH compression helps/hurts.
9. **Report and verdict.** Write `docs/benchmarks/results/minicpm-o55-cpmo-desktop.md`
   with environment, versions, exact config (redacted), smoke results,
   latency numbers, limitations found, and a go/no-go recommendation: keep as
   a personal voice front-end for the Mac/Glimmer stack, iterate, or drop.
   Update `docs/benchmarks/results/README.md` if the result is kept, add a
   model/engine note under `docs/models/` or `docs/engines/` only if it earns
   a place, and add the source links to `docs/sources.md`.
10. **Cleanup.** Stop tunnels and the Mac deploy when not in use; remove any
    temporary files; run a secret scan (`git grep -i` for token/key patterns)
    before commit; leave ADR 0002 and the local ranking unchanged.

## Open risks

- Windows package is experimental and not verified on real hardware; if the
  harness fails to start or audio devices misbehave, fall back to the browser
  client on the PC or run the harness on the Mac (then actions would be on the
  Mac, which defeats the goal - document as blocker).
- In-app screen sharing is macOS 15+ native; Windows depends on WebView2. The
  camera/mic path through WebView2 is the most likely failure point.
- Full-duplex over a tunnel adds latency and audio/video bandwidth; Wi-Fi or
  VPN can make video unusable. Audio-only first.
- Background task model quality: the foreground is a 3B-active MoE, so real
  work depends on the background model and the delegated CLI agents. Do not
  judge coding quality of MiniCPM-o itself here.
- Model + Glimmer together may pressure 48 GB unified memory; measure or run
  one at a time.
- ASR for Portuguese is not local; transcripts/history may be Chinese
  characters unless the remote ASR is configured.

## Steps

- [ ] Deploy MiniCPM-o 5.5 Q4_K_M on the Mac; record versions, disk, memory.
- [ ] Open SSH tunnels 8066 (+ 8000 if Glimmer background); verify handshake.
- [ ] Install CPM-o Desktop on Windows; configure foreground/background/ASR.
- [ ] Smoke A: pt-BR voice + barge-in latency.
- [ ] Smoke B: local action executes on Windows (file/command + approval card).
- [ ] Smoke C: delegation to one local CLI agent, spoken summary, cancel.
- [ ] Smoke D: screen/camera conditional on Windows; record result.
- [ ] Latency/bandwidth notes and report + verdict.
- [ ] Sources, cleanup, secret scan, commit.

## Done when

`docs/benchmarks/results/minicpm-o55-cpmo-desktop.md` exists with the split
setup verified (model on Mac, actions on Windows) or the exact blocker
documented, latency notes recorded, and the go/no-go recommendation written.
ADR 0002 and the local model ranking stay untouched.
