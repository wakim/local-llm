#!/usr/bin/env python3
"""Vision and screen-grounding smoke test against a Splash OpenAI-compatible endpoint.

Sends the synthetic 1280x720 screenshot (scripts/fixtures/vision-smoke.png) with
deterministic checks: OCR of the action buttons, which sidebar item is selected,
checkbox state, and pixel grounding for two click targets. Stdlib only.

Usage:
  python scripts/vision_smoke.py --runs 3 --json docs/benchmarks/results/vision-inkling.json
"""
import argparse
import base64
import http.client
import json
import re
import time
from datetime import date
from pathlib import Path

# Layout constants for scripts/fixtures/vision-smoke.png (origin top-left).
BUTTON_LABELS = ["Cancel", "Save changes", "Delete account"]
SETTINGS_RECT = (16, 264, 228, 44)       # sidebar item "Settings"
DELETE_RECT = (1110, 620, 150, 56)       # "Delete account" button

CASES = [
    {
        "name": "ocr_buttons",
        "prompt": (
            "Look at the three buttons at the bottom right of the screenshot. "
            "Reply with only their labels, separated by commas, in left-to-right order. "
            "Do not add any other text."
        ),
        "kind": "text",
    },
    {
        "name": "selected_sidebar",
        "prompt": "Which sidebar item is selected (highlighted in blue)? Reply with only its label and nothing else.",
        "kind": "text",
    },
    {
        "name": "checkbox_state",
        "prompt": "Is the 'Email notifications' checkbox checked or unchecked? Reply with only one word: checked or unchecked.",
        "kind": "text",
    },
    {
        "name": "ground_delete_account",
        "prompt": (
            "I want to delete my account. Reply with only a JSON object on one line: "
            '{"label": "<button label>", "x": <pixel x>, "y": <pixel y>} giving the center of '
            "the button to click. Coordinates are pixels in the 1280x720 image with the origin "
            "at the top-left. No markdown, no extra text."
        ),
        "kind": "ground",
        "expect_label": "delete account",
        "rect": DELETE_RECT,
    },
    {
        "name": "ground_settings_sidebar",
        "prompt": (
            "I want to open settings. Reply with only a JSON object on one line: "
            '{"label": "<item label>", "x": <pixel x>, "y": <pixel y>} giving the center of '
            "the sidebar item to click. Coordinates are pixels in the 1280x720 image with the "
            "origin at the top-left. No markdown, no extra text."
        ),
        "kind": "ground",
        "expect_label": "settings",
        "rect": SETTINGS_RECT,
    },
]


def normalize_text(text):
    text = (text or "").strip().strip("\"'").strip()
    return re.sub(r"[.!]+$", "", text).strip()


def parse_json_object(text):
    if not text:
        return None
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    raw = fenced.group(1) if fenced else None
    if raw is None:
        match = re.search(r"\{.*\}", text, re.S)
        raw = match.group(0) if match else None
    if raw is None:
        return None
    try:
        obj = json.loads(raw)
    except Exception:
        return None
    return obj if isinstance(obj, dict) else None


def evaluate(case, content):
    if case["kind"] == "text":
        text = normalize_text(content)
        if case["name"] == "ocr_buttons":
            low = text.lower()
            positions = [low.find(label.lower()) for label in BUTTON_LABELS]
            passed = all(pos >= 0 for pos in positions) and positions == sorted(positions)
            return {"passed": passed, "answer": text, "expected_order": BUTTON_LABELS}
        if case["name"] == "selected_sidebar":
            return {"passed": text.lower() == "settings", "answer": text, "expected": "Settings"}
        if case["name"] == "checkbox_state":
            return {"passed": text.lower() == "checked", "answer": text, "expected": "checked"}
    if case["kind"] == "ground":
        obj = parse_json_object(content)
        if not obj:
            return {"passed": False, "parsed": None}
        label = str(obj.get("label", ""))
        x, y = obj.get("x"), obj.get("y")
        numbers = isinstance(x, (int, float)) and isinstance(y, (int, float))
        rx, ry, rw, rh = case["rect"]
        inside = bool(numbers) and rx <= x <= rx + rw and ry <= y <= ry + rh
        label_ok = case["expect_label"] in label.lower()
        cx, cy = rx + rw / 2, ry + rh / 2
        detail = {
            "parsed": obj,
            "label_ok": label_ok,
            "inside_expected_rect": inside,
            "expected_rect": case["rect"],
            "expected_center": [cx, cy],
        }
        if numbers:
            detail["distance_to_center_px"] = round(((x - cx) ** 2 + (y - cy) ** 2) ** 0.5, 1)
        return {"passed": bool(label_ok and inside), **detail}
    return {"passed": False}


def post_chat(host, port, payload, timeout):
    body = json.dumps(payload).encode()
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    t0 = time.perf_counter()
    conn.request("POST", "/v1/chat/completions", body=body,
                 headers={"Content-Type": "application/json"})
    resp = conn.getresponse()
    raw = resp.read()
    latency = time.perf_counter() - t0
    conn.close()
    if resp.status != 200:
        raise SystemExit(f"HTTP {resp.status}: {raw[:500]!r}")
    return json.loads(raw), latency


def main():
    root = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8000")
    ap.add_argument("--model", default="lmstudio-community/Inkling-2-Mini-MLX-4bit")
    ap.add_argument("--image", default=str(root / "fixtures" / "vision-smoke.png"))
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=512)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--json", default="")
    args = ap.parse_args()

    host, port = args.base_url.replace("http://", "").split("/")[0].split(":")
    host, port = host, int(port)
    image_b64 = base64.b64encode(Path(args.image).read_bytes()).decode()
    image_url = "data:image/png;base64," + image_b64

    rows = []
    for run in range(1, args.runs + 1):
        for case in CASES:
            payload = {
                "model": args.model,
                "messages": [{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": case["prompt"]},
                        {"type": "image_url", "image_url": {"url": image_url}},
                    ],
                }],
                "temperature": args.temperature,
                "max_tokens": args.max_tokens,
                "stream": False,
            }
            data, latency = post_chat(host, port, payload, args.timeout)
            choice = (data.get("choices") or [{}])[0]
            message = choice.get("message") or {}
            content = message.get("content") or ""
            reasoning = message.get("reasoning_content") or ""
            usage = data.get("usage") or {}
            check = evaluate(case, content)
            row = {
                "date": date.today().isoformat(),
                "model": args.model,
                "case": case["name"],
                "run": run,
                "passed": check["passed"],
                "latency_s": round(latency, 2),
                "finish_reason": choice.get("finish_reason"),
                "usage": usage,
                "content": content,
                "reasoning_content": reasoning,
                "check": check,
            }
            rows.append(row)
            print(json.dumps({
                "case": case["name"], "run": run, "passed": check["passed"],
                "latency_s": row["latency_s"], "finish_reason": row["finish_reason"],
                "content": content[:300],
            }, ensure_ascii=False))
    passed = sum(1 for r in rows if r["passed"])
    print(f"summary: {passed}/{len(rows)} passed")
    if args.json:
        out = Path(args.json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({
            "date": date.today().isoformat(),
            "model": args.model,
            "image": Path(args.image).relative_to(root).as_posix() if str(args.image).startswith(str(root)) else args.image,
            "temperature": args.temperature,
            "max_tokens": args.max_tokens,
            "runs": args.runs,
            "records": rows,
        }, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"wrote {out}")


if __name__ == "__main__":
    main()
