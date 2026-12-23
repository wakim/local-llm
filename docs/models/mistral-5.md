# Mistral 5 Flash and Nano

Mistral + NVIDIA preview open-weights models released 2026-12-17.

| Model | Total / active | Context | Notes |
| --- | --- | --- | --- |
| Mistral 5 Flash (preview) | 422B / 24B | 1M | Open weights; API pricing ~$0.21 input / $0.60 output per 1M tokens; uses ~197 GB in oMLX -> does not fit 48 GB locally |
| Mistral 5 Nano (preview) | 95B / 7B | - | Fits one Hopper GPU in servers; API ~$0.105 per 1M input tokens; local 48 GB fork below |

## Mistral 5 Nano 48 GB fork (not recommended for now)

- Community build `botdevhq/Mistral-5-Nano-95B-MLX-48GB` (~35 GB) uses a fork of mlx-serve, not oMLX.
- Author warns it has not been tested on a physical 48 GB Mac and recommends 32k context (up to 64k).
- oMLX asks for 64 GB for the Nano.
- Reported ~42 tok/s on an M4 Pro (different memory and GPU class).

Conclusion: Mistral 5 models are server/API-class for our setup; Glimmer 1.5 and Qwen4 remain the local candidates.