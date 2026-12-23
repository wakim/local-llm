# MacBook Pro 16" — M4 Max (48 GB)

## Specs

- Apple M4 Max, 48 GB unified memory, 1 TB SSD
- GPU: 40-core class (same GPU core count used by most 48 GB community benchmarks)
- OS: macOS 27.3.1 (updated by the user on 23/12/2026; the last SSH check before the reboot reported 26.7.2 / build 25G332). Meets Splash's M3+ and macOS 26.4+ requirement
- Disk free: ~896 GB available on `/` (confirmed 23/12/2026)

## Role

Primary LLM inference server. Runs the model weights, KV cache, and OpenAI-compatible API. The Windows PC only sends requests and controls the machine over SSH.

## Memory budget

- Default GPU wired-memory limit on a 48 GB Mac is about **36 GB**. Close heavy apps while serving a model.
- Example memory estimates (weights + KV cache; buffers and draft model add a few GB):

| Model | Weights | KV cache at 400k (16-bit / 8-bit) | Total (16-bit) | Notes |
| --- | ---: | --- | ---: | --- |
| Muse Glimmer 1.5 4-bit | ~17-18.6 GB | 5.5 / 2.7 GB | ~23 GB | Fits 1M context too (~24 GB with 8-bit cache) |
| Qwen4-35B-A3B Balanced | ~22.6 GB | 8.4 / 4.2 GB | ~31 GB | Tight for 1M |
| Inkling 2 Mini 4-bit | ~17 GB | 13.4 / 6.7 GB | ~31 GB | MTPLX limits 48 GB Macs to ~434k |

- If a very large context needs more memory, raise the GPU limit temporarily from a local Terminal on the Mac (resets on reboot):

  ~~~bash
  sudo sysctl iogpu.wired_limit_mb=40960
  ~~~

  This leaves only ~8 GB for macOS and can freeze the Mac if other apps are open.

## Power and availability

- Keep the Mac on AC power and enable High Power mode (Settings > Battery) while serving.
- Prevent sleep on AC power:

  ~~~bash
  sudo pmset -c sleep 0
  ~~~

- Keep disk free: ~40 GB for the Qwen4 setup, ~100 GB to test multiple models; Glimmer 4-bit needs ~19 GB for weights plus the draft model and caches.
- First model load from SSD takes seconds (5-20 s; Splash's very first start can take ~79 s due to a one-off measuring step). Keep the server running or use `--idle-release off` to avoid paying it repeatedly.

## Measured/community speeds on M4 Max

See [models comparison](../models/comparison.md) and [published benchmarks](../benchmarks/published.md). On an M4 Max 64 GB, Splash 1.9.0 + DFlash2 with the Shiftedx Glimmer build reached **~95 tok/s** average generation, **532 tok/s prefill**, and **21.5 s** first token for a 10.7k-token agent prompt.