#!/usr/bin/env python3
"""Warm a Splash prefix cache with the exact system prompt + tool schemas prefix.

Run it right after the server starts (or after an idle release) so the first
real request hits the cache instead of paying the full prefill. Uses the same
deterministic prompts as bench_ttft.py.
"""
import argparse
from bench_ttft import TOOLS, build_messages, post_stream


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8000")
    ap.add_argument("--model", default="Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX")
    ap.add_argument("--kind", choices=["chat", "agent"], default="agent")
    ap.add_argument("--target-tokens", type=int, default=13150)
    args = ap.parse_args()

    host, port = args.base_url.replace("http://", "").split("/")[0].split(":")
    payload = {
        "model": args.model,
        "messages": build_messages(args.kind, args.target_tokens),
        "stream": True,
        "stream_options": {"include_usage": True},
        "max_tokens": 1,
        "temperature": 1.0,
        "top_p": 0.95,
    }
    if args.kind == "agent":
        payload["tools"] = TOOLS
    ttft, total, usage, _ = post_stream(host, int(port), payload, timeout=600)
    tokens = (usage or {}).get("prompt_tokens", "?")
    first = f"{ttft:.2f} s" if ttft is not None else "n/a (no delta with max_tokens=1)"
    print(f"prefix warmed: {tokens} prompt tokens, first delta at {first}, done in {total:.2f} s")


if __name__ == "__main__":
    main()
