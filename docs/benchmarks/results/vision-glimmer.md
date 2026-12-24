# Vision and screen-grounding smoke test — Muse Glimmer 1.5

Measured on 2026-12-24 on the MacBook Pro M4 Max 48 GB: Splash 1.9.1 serving `Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX`, flags `--reasoning-effort low --persistent-cache --idle-release off --max-memory 28G`, from the Windows PC through the SSH tunnel with `scripts/vision_smoke.py` (temperature 0, max_tokens 512, 3 runs per case). Same fixture and checks as [vision-inkling.md](vision-inkling.md).

## Results — 15/15 checks passed

Run 1 was the first request of each case on a fresh server; runs 2-3 repeated it, so they likely benefit from the prefix cache.

| Case | Answer (3/3 runs) | Run 1 | Runs 2-3 avg | Pass |
| --- | --- | ---: | ---: | ---: |
| `ocr_buttons` | `Cancel, Save changes, Delete account` | 4.69 s | 0.47 s | 3/3 |
| `selected_sidebar` | `Settings` | 3.08 s | 0.59 s | 3/3 |
| `checkbox_state` | `checked` | 3.01 s | 0.55 s | 3/3 |
| `ground_delete_account` | `{"label": "Delete account", "x": 1182, "y": 645}` | 4.16 s | 1.57 s | 3/3 |
| `ground_settings_sidebar` | `{"label": "Settings", "x": 130, "y": 285}` | 4.85 s | 2.26 s | 3/3 |

## Compared with Inkling 2 Mini

Both passed 15/15. Grounding distance to the target center: Glimmer 4.2 px (Delete account) and 1.0 px (Settings); Inkling 0-1 px on both. Glimmer prompts were 1,370-1,423 tokens per request against Inkling's 616-679.

Raw traces: [vision-glimmer.json](vision-glimmer.json). Smoke test only: one synthetic screenshot with large targets.
