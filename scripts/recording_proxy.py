#!/usr/bin/env python3
"""Recording pass-through proxy for an OpenAI-compatible llama.cpp server.

Forwards requests to --upstream and appends one JSON line per /v1/chat/completions
call to --log with request settings and the response summary (finish_reason,
usage, separate reasoning/content/tool_calls, latency and timings). Existing
suites point at this proxy so reasoning tokens and truncations are recorded
without patching each suite.
"""
import argparse
import http.client
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LOCK = threading.Lock()
ARGS = None


def summarize_request(path, raw):
    meta = {"path": path}
    try:
        body = json.loads(raw.decode("utf-8"))
    except Exception:
        meta["body_bytes"] = len(raw)
        return meta, raw
    if not path.startswith("/v1/chat/completions"):
        meta["body_bytes"] = len(raw)
        return meta, raw
    messages = body.get("messages") or []
    tools = body.get("tools") or []
    meta.update({
        "model": body.get("model"),
        "n_messages": len(messages),
        "prompt_chars": sum(len(json.dumps(m, ensure_ascii=False)) for m in messages),
        "n_tools": len(tools),
        "tool_choice": body.get("tool_choice"),
        "temperature": body.get("temperature"),
        "top_p": body.get("top_p"),
        "seed": body.get("seed"),
        "max_tokens": body.get("max_tokens"),
        "stream": bool(body.get("stream")),
        "reasoning_effort": body.get("reasoning_effort"),
        "chat_template_kwargs": body.get("chat_template_kwargs"),
    })
    return meta, raw


def parse_sse(lines):
    content, reasoning = [], []
    tool_calls = {}
    usage = None
    timings = None
    finish_reason = None
    first_token_s = None
    for line in lines:
        if not line.startswith(b"data:"):
            continue
        data = line[5:].strip()
        if data == b"[DONE]":
            continue
        try:
            chunk = json.loads(data.decode("utf-8"))
        except Exception:
            continue
        if chunk.get("usage"):
            usage = chunk["usage"]
        if chunk.get("timings"):
            timings = chunk["timings"]
        for choice in chunk.get("choices") or []:
            delta = choice.get("delta") or {}
            if first_token_s is None and (delta.get("content") or delta.get("reasoning_content") or delta.get("tool_calls")):
                first_token_s = time.perf_counter()
            if choice.get("finish_reason"):
                finish_reason = choice["finish_reason"]
            if delta.get("content"):
                content.append(delta["content"])
            if delta.get("reasoning_content"):
                reasoning.append(delta["reasoning_content"])
            for tc in delta.get("tool_calls") or []:
                idx = tc.get("index", len(tool_calls))
                slot = tool_calls.setdefault(idx, {"id": None, "type": "function", "function": {"name": "", "arguments": ""}})
                if tc.get("id"):
                    slot["id"] = tc["id"]
                fn = tc.get("function") or {}
                if fn.get("name"):
                    slot["function"]["name"] += fn["name"]
                if fn.get("arguments"):
                    slot["function"]["arguments"] += fn["arguments"]
    return {
        "content": "".join(content),
        "reasoning_content": "".join(reasoning),
        "tool_calls": [tool_calls[k] for k in sorted(tool_calls)],
        "usage": usage,
        "timings": timings,
        "finish_reason": finish_reason,
    }, first_token_s


def count_tokens(text):
    if not text:
        return 0
    try:
        conn = http.client.HTTPConnection(ARGS.upstream_host, ARGS.upstream_port, timeout=60)
        body = json.dumps({"content": text, "add_special": False, "parse_special": False}).encode("utf-8")
        conn.request("POST", "/tokenize", body=body, headers={"Content-Type": "application/json"})
        resp = conn.getresponse()
        raw = resp.read()
        conn.close()
        if resp.status == 200:
            return len((json.loads(raw.decode("utf-8")).get("tokens") or []))
    except Exception:
        pass
    return None


def annotate(rec):
    resp = rec.get("response")
    if not isinstance(resp, dict):
        return
    usage = resp.get("usage") or {}
    rt = count_tokens(resp.get("reasoning_content") or "")
    ct = count_tokens(resp.get("content") or "")
    resp["reasoning_tokens"] = rt
    resp["content_tokens"] = ct
    if usage.get("completion_tokens") is not None and rt is not None:
        resp["reasoning_share"] = round(rt / max(usage["completion_tokens"], 1), 4)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        return

    def _forward(self, method):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        if (ARGS.default_max_tokens and self.path.startswith("/v1/chat/completions") and raw):
            try:
                body = json.loads(raw.decode("utf-8"))
                if body.get("max_tokens") is None:
                    body["max_tokens"] = ARGS.default_max_tokens
                    raw = json.dumps(body).encode("utf-8")
            except Exception:
                pass
        meta, _ = summarize_request(self.path, raw)
        t0 = time.perf_counter()
        upstream = http.client.HTTPConnection(ARGS.upstream_host, ARGS.upstream_port, timeout=ARGS.timeout)
        headers = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "connection", "accept-encoding", "content-length")}
        if length:
            headers["Content-Length"] = str(len(raw))
        upstream.request(method, self.path, body=raw if length else None, headers=headers)
        resp = upstream.getresponse()
        rec = {"ts": time.time(), "request": meta, "status": resp.status}
        if self.path.startswith("/v1/chat/completions") and resp.status == 200:
            if meta.get("stream"):
                self.send_response(resp.status)
                self.send_header("Content-Type", resp.getheader("Content-Type", "text/event-stream"))
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()
                lines = []
                while True:
                    line = resp.readline()
                    if not line:
                        break
                    lines.append(line)
                    self.wfile.write(line)
                    self.wfile.flush()
                parsed, first_token = parse_sse(lines)
                rec["response"] = parsed
                annotate(rec)
                rec["first_token_s"] = round(first_token - t0, 3) if first_token else None
                rec["latency_s"] = round(time.perf_counter() - t0, 3)
            else:
                body = resp.read()
                rec["latency_s"] = round(time.perf_counter() - t0, 3)
                try:
                    data = json.loads(body.decode("utf-8"))
                    choice = (data.get("choices") or [{}])[0]
                    msg = choice.get("message") or {}
                    rec["response"] = {
                        "content": msg.get("content") or "",
                        "reasoning_content": msg.get("reasoning_content") or "",
                        "tool_calls": msg.get("tool_calls") or [],
                        "usage": data.get("usage"),
                        "timings": data.get("timings"),
                        "finish_reason": choice.get("finish_reason"),
                    }
                    annotate(rec)
                except Exception as exc:
                    rec["parse_error"] = repr(exc)
                    rec["raw_preview"] = body[:500].decode("utf-8", "replace")
                self.send_response(resp.status)
                self.send_header("Content-Type", resp.getheader("Content-Type", "application/json"))
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
        else:
            body = resp.read()
            rec["latency_s"] = round(time.perf_counter() - t0, 3)
            rec["body_bytes"] = len(body)
            self.send_response(resp.status)
            self.send_header("Content-Type", resp.getheader("Content-Type", "application/json"))
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
        upstream.close()
        if ARGS.log and self.path.startswith("/v1/chat/completions"):
            with LOCK:
                with open(ARGS.log, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def do_GET(self):
        self._forward("GET")

    def do_POST(self):
        self._forward("POST")

    def do_DELETE(self):
        self._forward("DELETE")


def main():
    global ARGS
    p = argparse.ArgumentParser()
    p.add_argument("--listen-port", type=int, default=8010)
    p.add_argument("--upstream", default="http://127.0.0.1:8000")
    p.add_argument("--log", required=True)
    p.add_argument("--default-max-tokens", type=int, default=0)
    p.add_argument("--timeout", type=int, default=5400)
    ARGS = p.parse_args()
    up = ARGS.upstream.replace("http://", "").rstrip("/")
    if ":" in up:
        ARGS.upstream_host, port = up.split(":")
        ARGS.upstream_port = int(port)
    else:
        ARGS.upstream_host, ARGS.upstream_port = up, 80
    server = ThreadingHTTPServer(("127.0.0.1", ARGS.listen_port), Handler)
    print(f"proxy listening on 127.0.0.1:{ARGS.listen_port} -> {ARGS.upstream}, log={ARGS.log}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
