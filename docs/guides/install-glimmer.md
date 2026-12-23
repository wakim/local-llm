# Runbook: install Muse Glimmer 1.5 on the Mac with Splash

Target: MacBook M4 Max 48 GB, macOS 26.4+, Splash 1.9.1+, model `Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX` (~18.6 GB) + DFlash2 draft.

## Phase 0 — pre-flight (over SSH from the PC)

~~~bash
ssh macbook "sw_vers; uname -m; sysctl -n machdep.cpu.brand_string; df -h /; system_profiler SPDisplaysDataType | grep -E 'Chipset|Cores'"
command -v brew || echo "Homebrew missing"
~~~

- Confirm macOS >= 26.4 and Apple Silicon (M4 Max).
- Ensure at least ~40 GB free disk for model + draft + caches.
- If Homebrew is missing, install it from https://brew.sh and restart the shell.

## Phase 1 — install Splash

~~~bash
ssh macbook "brew install incoai/tap/splash && brew upgrade splash || true"
ssh macbook "splash --version && splash serve --help"
~~~

Official app alternative: download `Splash.dmg` from GitHub Releases (1.9.1 or newer), drag to Applications.

## Phase 2 — start the server (persistent cache, model kept loaded)

~~~bash
ssh macbook
# On the Mac (inside tmux or nohup):
splash serve \
  --model Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX \
  --reasoning-effort low \
  --persistent-cache \
  --idle-release off \
  --max-memory 28G
~~~

- First start downloads the model + DFlash2 draft (`meta-models/Muse-Glimmer-1.5-30B-assistant`); wait for `Ready`.
- Add `--language-only` if you do not need image/video input.
- Optional: add `--kv-format q4_gs32_zpf16` only if memory is tight at long context (1.9.1 4-bit KV, less memory per token; not a speed win for short prompts).
- Do not pass `--disable-ane`; it disables Neural Engine prefill acceleration.

## Phase 3 — verify API through the SSH tunnel

On the PC, keep a tunnel open:

~~~powershell
ssh -N -L 8000:127.0.0.1:8000 macbook
~~~

In another PC terminal:

~~~powershell
curl.exe http://127.0.0.1:8000/v1/models

curl.exe http://127.0.0.1:8000/v1/chat/completions `
  -H "Content-Type: application/json" `
  -d '{\"model\":\"Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX\",\"messages\":[{\"role\":\"user\",\"content\":\"Responda em uma frase: o que e um cache de prefixo?\"}],\"max_tokens\":128}'
~~~

- Check the response, then check memory pressure on the Mac (`ssh macbook "vm_stat; ps -o pid,rss,comm -ax | sort -k2 -nr | head"` or Splash's dashboard).

## Phase 4 — baseline measurements

Record in `docs/benchmarks/results/ttft-splash.csv`:

1. Cold TTFT on a ~10k-token prompt (or an agent prompt) with the model freshly loaded.
2. Warm TTFT on the second and third turn (cached prefix).
3. After restarting the server with `--persistent-cache` (should hit SSD cache).
4. Decode tok/s at 4k / 32k context.
5. Peak memory.

## Phase 5 — tool calling validation (important for coding agents)

- Send a request with `tools` / function schema and verify `message.tool_calls` is structured (not prose only).
- If tool calls fail on official Splash: test oMLX 0.8.9 with the settings in `docs/models/muse-glimmer-1.5.md`, keeping the same model weights; record results and update ADR 0001.

## Rollback / stop

- Stop with Ctrl+C in the server terminal, or kill the `splash serve` process; disable `--persistent-cache` / remove `~/Library/Caches/Splash/prefix-cache` to free disk.
- oMLX fallback: install from Releases DMG or `brew tap jundot/omlx https://github.com/jundot/omlx && brew install jundot/omlx/omlx`, model dir with the MLX build + draft, settings JSON as above.

## Acceptance criteria

- `GET /v1/models` responds through the SSH tunnel.
- A chat completion returns coherent text; tool call test returns structured `tool_calls`.
- Baseline TTFT / tok/s documented; Glimmer stays under the 36 GB GPU limit with headroom.