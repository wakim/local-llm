# Experiment: LocalMaxxer v0.3 on the Mac

Task T22 ([#23](https://github.com/wakim/local-llm/issues/23)), opened 2026-12-28.

Source: [LocalMaxxer on X](https://x.com/LocalMaxxer/status/2137125424568098952):

> LocalMaxxer v0.3: We sliced DeepSeek's drafter 8GB -> 2GB to fit on 8GB GPUs
> and made it run on 16GB RAM at 30 tok/s.

Repo: <https://github.com/LocalMaxxer/LocalMaxxer> (MIT). Release v0.3.0
published 2026-12-26. Website: <https://localmaxxer.org>.

## What can and cannot be tested on the Mac

- **DeepSeek V4.1 Flash (1214) from the post: not on the Mac.** The README lists
  it as Windows and Linux only ("For DeepSeek ... Mac: Not on Mac yet"), needs
  an 8 GB discrete GPU, 16 GB RAM and an NVMe drive, and downloads 235.9 GB.
  Out of scope until upstream ships a macOS path.
- **LocalMaxxer itself: testable.** macOS Apple Silicon (M1 or newer, macOS 13+);
  release ships `LocalMaxxer-macos-arm64.dmg` (91 MB). On Mac it runs Qwen 4
  (35B-A3B) and LFM2.5 8B-A1B. Vendor table for the M4 Max: 180 tok/s chat,
  125 tok/s agent. Mac model sizes: Qwen 4 Compact 2-bit 23.4 GB, Standard
  4-bit 32.9 GB, High 5-bit 42.4 GB (up to 8-bit 49 GB); LFM2.5 8B-A1B 5.2 GB.
  The Mac (48 GB RAM, ~36 GB GPU limit, ~801 GB free disk on 24/12) fits the
  Compact and Standard builds; Standard is tight against the GPU limit.
- **Not a harness backend.** The app is Electron plus a Rust engine driven over
  IPC (`lmx-engine serve --parent-pid`); the repo has no OpenAI-compatible
  HTTP server, so it cannot plug into OpenCode through the tunnel. The engine
  CLI does have `generate <first-shard.gguf> <message> ...` and `bench`, and
  loads GGUF shards, so speed can be measured headlessly on the Mac.

## Costs and risks

- 23.4 to 42.4 GB of new GGUF weights to download; the existing MLX Qwen4 build
  on the Mac is not reused. Confirm the GBs with the user before downloading.
- The engine uses its own Metal shaders (less mature than Splash/oMLX on macOS)
  and the app must be allowed under Privacy & Security > Open Anyway, which may
  need the user at the Mac.
- Qwen4-35B-A3B is already in the roster (T17 on Splash), so this is an engine
  experiment **outside the model-selection round**. The matrix changes only if
  the user decides to swap engines.

## Proposed plan

1. Confirm with the user the model (Qwen 4 or LFM2.5), the quant (Compact
   2-bit 23.4 GB, Standard 4-bit 32.9 GB, or smaller LFM2.5 5.2 GB) and the
   download.
2. Install LocalMaxxer v0.3.0 on the Mac (dmg or install.sh) and record the
   version; if Gatekeeper blocks remote install, the user opens the app once.
3. Serve Qwen 4 on the Mac with LocalMaxxer (app GUI, or `lmx-engine generate`
   from the app bundle for a headless measurement).
4. Record load time, TTFT, decode tok/s (chat and agent where reachable) and
   peak memory; compare with Splash Qwen 4 numbers and the vendor M4 Max claim
   (180 chat / 125 agent tok/s).
5. Chat smoke test (a coding prompt such as the vendor's single-file HTML test)
   to confirm the Mac engine works end to end. Tool-call suites are not
   applicable without an API endpoint.
6. Write `docs/benchmarks/results/localmaxxer-mac.md`, update
   `docs/engines/comparison.md` if the result is useful, stop the app and
   engine at the end of the session.

## Done when

Either the experiment is dropped with the reason recorded, or Qwen 4 is served
on the Mac through LocalMaxxer with load time, TTFT, decode tok/s, peak memory
and a chat smoke result recorded, and the app and engine are stopped. DeepSeek
stays out of scope while it is Windows/Linux only.
