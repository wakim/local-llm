#!/usr/bin/env python3
"""Measure TTFT and decode speed against a Splash OpenAI-compatible endpoint.

Stdlib only. Sends a streaming chat completion, measures the time to the first
content/reasoning delta, derives decode tok/s from the final usage, reads the
peak Metal allocation from /status, and appends one row per run to the CSV.

Prompts are generated deterministically, so runs are comparable. Use
--save-prompts to write them next to this script for inspection.
"""
import argparse
import csv
import http.client
import json
import os
import time
import urllib.request
from datetime import date

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": name,
            "description": desc,
            "parameters": {"type": "object", "properties": props, "required": list(props)},
        },
    }
    for name, desc, props in [
        ("read_file", "Read a text file from the workspace.", {"path": {"type": "string", "description": "Path relative to the workspace root."}, "start_line": {"type": "integer"}, "end_line": {"type": "integer"}}),
        ("write_file", "Create or overwrite a file with the given content.", {"path": {"type": "string"}, "content": {"type": "string"}}),
        ("edit_file", "Replace an exact string in a file.", {"path": {"type": "string"}, "old_string": {"type": "string"}, "new_string": {"type": "string"}}),
        ("list_dir", "List the entries of a directory.", {"path": {"type": "string"}, "recursive": {"type": "boolean"}}),
        ("run_command", "Run a shell command and return stdout, stderr and the exit code.", {"command": {"type": "string"}, "timeout_s": {"type": "integer"}}),
        ("search_text", "Search the workspace for a regular expression.", {"pattern": {"type": "string"}, "glob": {"type": "string"}}),
        ("fetch_url", "Fetch an http(s) URL and return the body as text.", {"url": {"type": "string"}, "max_bytes": {"type": "integer"}}),
        ("get_weather", "Return the current weather for a city.", {"city": {"type": "string"}, "units": {"type": "string", "enum": ["metric", "imperial"]}}),
    ]
]

TOPICS = [
    "The engine keeps the KV cache in fixed-size blocks and evicts the least recently used block when the budget is tight.",
    "Every request is admitted only after the scheduler reserves its worst-case memory, so a long prompt cannot starve a short one.",
    "Draft rows are verified against the target model before any of them is committed to the output.",
    "Prefix reuse is tracked at block granularity; a cached block is served from disk when memory no longer holds it.",
    "Tool schemas are rendered into the system prompt by the chat template, which changes the prefix whenever a tool changes.",
    "A sliding window model keeps only the last N attention entries of each layer, so its cache grows slower than the context.",
    "Speculative decoding pays off while acceptance stays above the cost of verifying the extra rows.",
    "The server reports thermal pressure and memory pressure in /status, which makes throttling visible to clients.",
    "Long prefill is split into chunks so that decoding requests keep their token cadence beside it.",
    "Persistent caches survive restarts and turn a cold first token into a warm one.",
]

def filler(n_chars):
    parts, i, total = [], 0, 0
    while total < n_chars:
        line = f"[{i:04d}] {TOPICS[i % len(TOPICS)]}"
        parts.append(line)
        total += len(line) + 1
        i += 1
    return "\n".join(parts)

def build_messages(kind, target_tokens):
    # ~3.6 characters per token for mixed English prose.
    target_chars = int(target_tokens * 3.6)
    if kind == "chat":
        return [{"role": "user", "content": "Context notes:\n" + filler(target_chars) + "\n\nQuestion: summarize the notes above in one sentence."}]
    system = (
        "You are a coding agent operating a workspace through tools. "
        "Follow the rules below strictly.\n\n" + filler(int(target_chars * 0.45)))
    task = (
        "Repository context:\n" + filler(int(target_chars * 0.45)) +
        "\n\nTask: find why the tests fail after the cache change and propose a minimal patch.")
    return [{"role": "system", "content": system}, {"role": "user", "content": task}]

def post_stream(host, port, payload, timeout):
    body = json.dumps(payload).encode()
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    t0 = time.perf_counter()
    conn.request("POST", "/v1/chat/completions", body=body,
                 headers={"Content-Type": "application/json", "Accept": "text/event-stream"})
    resp = conn.getresponse()
    if resp.status != 200:
        raise SystemExit(f"HTTP {resp.status}: {resp.read()[:400]!r}")
    ttft = None
    usage = None
    deltas = 0
    while True:
        line = resp.readline()
        if not line:
            break
        line = line.strip()
        if not line.startswith(b"data:"):
            continue
        data = line[5:].strip()
        if data == b"[DONE]":
            break
        chunk = json.loads(data)
        if chunk.get("usage"):
            usage = chunk["usage"]
        for choice in chunk.get("choices") or []:
            delta = choice.get("delta") or {}
            if delta.get("content") or delta.get("reasoning_content"):
                deltas += 1
                if ttft is None:
                    ttft = time.perf_counter() - t0
    t_end = time.perf_counter() - t0
    conn.close()
    return ttft, t_end, usage, deltas

def peak_memory_gb(base_url):
    try:
        with urllib.request.urlopen(base_url + "/status", timeout=10) as r:
            status = json.load(r)
        return status["memory_actual"]["peak_bytes"] / (1024 ** 3)
    except Exception:
        return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8000")
    ap.add_argument("--model", default="Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX")
    ap.add_argument("--kind", choices=["chat", "agent"], default="agent")
    ap.add_argument("--target-tokens", type=int, default=10700)
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--max-tokens", type=int, default=256)
    ap.add_argument("--timeout", type=int, default=1800, help="socket timeout in seconds; long-context prefill needs more than 600s")
    ap.add_argument("--label", default="cold", help="cold_warm field: cold, warm or cached")
    ap.add_argument("--notes", default="")
    ap.add_argument("--csv", default="")
    ap.add_argument("--save-prompts", action="store_true")
    ap.add_argument("--quant", default="MLX 4-bit QAD INT4")
    ap.add_argument("--draft", default="DFlash2")
    ap.add_argument("--engine", default="splash")
    ap.add_argument("--engine-version", default="1.9.1")
    ap.add_argument("--flags", default="--reasoning-effort low --persistent-cache --idle-release off --max-memory 28G")
    args = ap.parse_args()

    host, port = args.base_url.replace("http://", "").split("/")[0].split(":")
    port = int(port)
    messages = build_messages(args.kind, args.target_tokens)
    tools = TOOLS if args.kind == "agent" else None

    if args.save_prompts:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prompts")
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, f"{args.kind}-{args.target_tokens}.json"), "w", encoding="utf-8") as f:
            json.dump({"messages": messages, "tools": tools}, f, indent=1)
        print(f"prompt saved under {out}")

    payload = {
        "model": args.model,
        "messages": messages,
        "stream": True,
        "stream_options": {"include_usage": True},
        "max_tokens": args.max_tokens,
        "temperature": 1.0,
        "top_p": 0.95,
    }
    if tools:
        payload["tools"] = tools

    rows = []
    for run in range(1, args.runs + 1):
        ttft, total, usage, deltas = post_stream(host, port, payload, timeout=args.timeout)
        completion = (usage or {}).get("completion_tokens") or deltas
        prompt_tokens = (usage or {}).get("prompt_tokens")
        decode = (completion - 1) / (total - ttft) if ttft and total > ttft and completion > 1 else None
        peak = peak_memory_gb(args.base_url)
        row = {
            "date": date.today().isoformat(),
            "engine": args.engine,
            "engine_version": args.engine_version,
            "model": args.model,
            "quant": args.quant,
            "draft": args.draft,
            "flags": args.flags,
            "prompt_tokens": prompt_tokens,
            "run_kind": f"{args.kind}-{args.target_tokens}",
            "cold_warm": args.label if args.runs == 1 else f"{args.label}-{run}",
            "ttft_s": round(ttft, 3) if ttft else None,
            # cold run only: first-token latency approximates prefill speed
            "prefill_tok_s": round(prompt_tokens / ttft, 1) if prompt_tokens and ttft and run == 1 else None,
            "decode_tok_s": round(decode, 1) if decode else None,
            "peak_mem_gb": round(peak, 1) if peak else None,
            "notes": args.notes,
        }
        rows.append(row)
        print(json.dumps(row))
    if args.csv:
        fieldnames = list(rows[0].keys())
        os.makedirs(os.path.dirname(args.csv) or ".", exist_ok=True)
        if os.path.exists(args.csv):
            with open(args.csv, newline="", encoding="utf-8") as f:
                header = next(csv.reader(f), [])
            if header and header != fieldnames:
                # older CSV without the new columns: migrate in place, blank for old rows
                with open(args.csv, newline="", encoding="utf-8") as f:
                    old_rows = list(csv.DictReader(f))
                with open(args.csv, "w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    for old in old_rows:
                        writer.writerow({k: old.get(k, "") for k in fieldnames})
        new = not os.path.exists(args.csv)
        with open(args.csv, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if new:
                writer.writeheader()
            writer.writerows(rows)
        print(f"appended {len(rows)} row(s) to {args.csv}")

if __name__ == "__main__":
    main()
