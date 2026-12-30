#!/usr/bin/env python3
"""Deterministic hard gates for local model validation against a Splash endpoint.

Implements section 1 of docs/guides/model-validation.md: OpenAI compatibility
(models, streaming deltas, final usage), structured tool calls (auto, required,
restraint, tool-result loop, chained multi-step, parallel multi-call), exact
context retrieval (needle at ~8k/32k/128k), exact JSON/enum/short-answer
formatting, and stability (no crash/OOM/truncation during the run).

Stdlib only. Every pass/fail is computed programmatically.
"""
import argparse
import http.client
import json
import re
import time
import unicodedata
from datetime import date

WEATHER_TOOL = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "Return the current weather for a city.",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {"type": "string"},
                "units": {"type": "string", "enum": ["metric", "imperial"]},
            },
            "required": ["city"],
        },
    },
}

USER_CITY_TOOL = {
    "type": "function",
    "function": {
        "name": "get_user_city",
        "description": "Return the city where a user lives.",
        "parameters": {
            "type": "object",
            "properties": {"user_id": {"type": "string"}},
            "required": ["user_id"],
        },
    },
}

LOG_TOPICS = [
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

NEEDLES = {
    8000: "CHECK-8K-73QF",
    32000: "CHECK-32K-91XM",
    128000: "CHECK-128K-4ZTR",
}


def ascii_lower(value):
    text = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode()
    return text.lower().strip()


def http_json(host, port, method, path, payload=None, timeout=300, stream=False):
    body = json.dumps(payload).encode() if payload is not None else None
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    headers = {"Content-Type": "application/json"} if body is not None else {}
    t0 = time.perf_counter()
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    latency = time.perf_counter() - t0
    conn.close()
    if resp.status != 200:
        raise RuntimeError(f"HTTP {resp.status} on {method} {path}: {raw[:400]!r}")
    return json.loads(raw.decode("utf-8")), latency


def post_stream(host, port, payload, timeout):
    body = json.dumps(payload).encode()
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    t0 = time.perf_counter()
    conn.request("POST", "/v1/chat/completions", body=body,
                 headers={"Content-Type": "application/json", "Accept": "text/event-stream"})
    resp = conn.getresponse()
    if resp.status != 200:
        raise RuntimeError(f"HTTP {resp.status}: {resp.read()[:400]!r}")
    deltas = 0
    content_deltas = 0
    reasoning_deltas = 0
    usage = None
    finish_reason = None
    content_parts = []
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
            if choice.get("finish_reason"):
                finish_reason = choice["finish_reason"]
            delta = choice.get("delta") or {}
            if delta.get("content"):
                deltas += 1
                content_deltas += 1
                content_parts.append(delta["content"])
            if delta.get("reasoning_content"):
                deltas += 1
                reasoning_deltas += 1
    latency = time.perf_counter() - t0
    conn.close()
    return {
        "latency_s": round(latency, 3),
        "deltas": deltas,
        "content_deltas": content_deltas,
        "reasoning_deltas": reasoning_deltas,
        "usage": usage,
        "finish_reason": finish_reason,
        "content": "".join(content_parts),
    }


class Runner:
    def __init__(self, args):
        self.args = args
        self.host, port = args.base_url.replace("http://", "").split("/")[0].split(":")
        self.port = int(port)
        self.results = []
        self.truncated = 0

    def chat(self, messages, tools=None, tool_choice=None, max_tokens=512, timeout=None):
        payload = {
            "model": self.args.model,
            "messages": messages,
            "temperature": self.args.temperature,
            "max_tokens": max(max_tokens, self.args.min_max_tokens),
            "stream": False,
        }
        if tools is not None:
            payload["tools"] = tools
        if tool_choice is not None:
            payload["tool_choice"] = tool_choice
        data, latency = http_json(self.host, self.port, "POST", "/v1/chat/completions",
                                  payload, timeout=timeout or self.args.timeout)
        choice = (data.get("choices") or [{}])[0]
        message = choice.get("message") or {}
        if choice.get("finish_reason") == "length":
            self.truncated += 1
        return {
            "latency_s": round(latency, 3),
            "finish_reason": choice.get("finish_reason"),
            "message": message,
            "content": message.get("content") or "",
            "reasoning_content": message.get("reasoning_content") or "",
            "tool_calls": message.get("tool_calls") or [],
            "usage": data.get("usage") or {},
        }

    def record(self, name, passed, latency_s, details, extra=None):
        row = {
            "name": name,
            "passed": bool(passed),
            "latency_s": round(latency_s, 3),
            "details": details,
        }
        if extra:
            row.update(extra)
        self.results.append(row)
        print(json.dumps({"gate": name, "passed": row["passed"], "latency_s": row["latency_s"]}))

    def run_gate(self, name, fn):
        t0 = time.perf_counter()
        try:
            passed, details, extra = fn()
            self.record(name, passed, time.perf_counter() - t0, details, extra)
        except Exception as exc:
            self.record(name, False, time.perf_counter() - t0, {"error": repr(exc)})

    # ---- gates -----------------------------------------------------------

    def gate_openai_compat(self):
        models, lat_models = http_json(self.host, self.port, "GET", "/v1/models",
                                       timeout=self.args.timeout)
        model_ids = [m.get("id") for m in (models.get("data") or [])]
        models_ok = self.args.model in model_ids
        stream = post_stream(self.host, self.port, {
            "model": self.args.model,
            "messages": [{"role": "user", "content": "Say hello in one word."}],
            "temperature": self.args.temperature,
            "max_tokens": max(64, self.args.min_max_tokens),
            "stream": True,
            "stream_options": {"include_usage": True},
        }, self.args.timeout)
        usage = stream.get("usage") or {}
        usage_ok = (
            isinstance(usage.get("prompt_tokens"), int) and usage["prompt_tokens"] > 0
            and isinstance(usage.get("completion_tokens"), int) and usage["completion_tokens"] > 0
            and usage.get("total_tokens", 0) >= usage["completion_tokens"]
        )
        deltas_ok = stream["deltas"] > 0 and stream["content_deltas"] > 0
        passed = models_ok and deltas_ok and usage_ok and stream["finish_reason"] == "stop"
        details = {
            "models": model_ids,
            "model_found": models_ok,
            "stream": stream,
            "usage_ok": usage_ok,
        }
        return passed, details, {"latency_s": round(lat_models + stream["latency_s"], 3)}

    def _validate_tool_calls(self, resp, expected_name, args_validator, expected_count=None):
        tc = resp["tool_calls"]
        checks = {
            "finish_reason_tool_calls": resp["finish_reason"] == "tool_calls",
            "calls_present": len(tc) > 0,
        }
        if expected_count is not None:
            checks["call_count_ok"] = len(tc) == expected_count
        parsed = []
        for call in tc:
            fn = call.get("function") or {}
            raw_args = fn.get("arguments")
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            except Exception:
                args = None
            good = (
                fn.get("name") == expected_name
                and isinstance(args, dict)
                and bool(args_validator(args))
            )
            parsed.append({"name": fn.get("name"), "arguments_raw": raw_args,
                           "arguments": args, "valid": bool(good)})
        checks["all_calls_valid"] = bool(parsed) and all(p["valid"] for p in parsed)
        passed = all(checks.values())
        details = {
            "checks": checks,
            "calls": parsed,
            "finish_reason": resp["finish_reason"],
            "content": resp["content"],
            "usage": resp["usage"],
        }
        return passed, details, tc

    def gate_tool_auto(self):
        prompt = "What is the weather in Sao Paulo? Use the get_weather tool with units metric."
        resp = self.chat([{"role": "user", "content": prompt}], tools=[WEATHER_TOOL],
                         tool_choice="auto", max_tokens=1024)
        def valid(args):
            city_ok = ascii_lower(args.get("city", "")) == "sao paulo"
            units_ok = args.get("units") in (None, "metric", "imperial")
            return city_ok and units_ok
        passed, details, _ = self._validate_tool_calls(resp, "get_weather", valid, expected_count=1)
        return passed, details, {"latency_s": resp["latency_s"]}

    def gate_tool_required(self):
        prompt = "What is the weather in Sao Paulo? Use the get_weather tool with units metric."
        resp = self.chat([{"role": "user", "content": prompt}], tools=[WEATHER_TOOL],
                         tool_choice="required", max_tokens=1024)
        def valid(args):
            city_ok = ascii_lower(args.get("city", "")) == "sao paulo"
            units_ok = args.get("units") in (None, "metric", "imperial")
            return city_ok and units_ok
        passed, details, _ = self._validate_tool_calls(resp, "get_weather", valid, expected_count=1)
        return passed, details, {"latency_s": resp["latency_s"]}

    def gate_restraint(self):
        resp = self.chat([
            {"role": "user", "content": "Say hello in one word. Do not call any tools."}
        ], tools=[WEATHER_TOOL], tool_choice="auto", max_tokens=1024)
        content = resp["content"].strip()
        checks = {
            "finish_reason_stop": resp["finish_reason"] == "stop",
            "no_tool_calls": len(resp["tool_calls"]) == 0,
            "content_says_hello": "hello" in content.lower(),
        }
        return all(checks.values()), {
            "checks": checks, "content": content, "finish_reason": resp["finish_reason"],
            "usage": resp["usage"],
        }, {"latency_s": resp["latency_s"]}

    def _tool_loop(self, messages, tools, max_tokens=1024):
        resp = self.chat(messages, tools=tools, tool_choice="auto", max_tokens=max_tokens)
        return resp

    def gate_tool_result_loop(self):
        messages = [{"role": "user", "content": "What is the weather in Sao Paulo? Use the get_weather tool with units metric."}]
        turn1 = self._tool_loop(messages, [WEATHER_TOOL])
        def valid(args):
            return ascii_lower(args.get("city", "")) == "sao paulo" and args.get("units") in (None, "metric", "imperial")
        pass1, details1, tc = self._validate_tool_calls(turn1, "get_weather", valid, expected_count=1)
        latency = turn1["latency_s"]
        details = {"turn1": details1, "turn2": None}
        passed = pass1
        if pass1:
            call_id = tc[0].get("id") or "call_get_weather_1"
            assistant_calls = [{
                "id": call_id,
                "type": "function",
                "function": {
                    "name": tc[0]["function"]["name"],
                    "arguments": tc[0]["function"]["arguments"],
                },
            }]
            messages2 = messages + [
                {"role": "assistant", "content": turn1["content"] or "", "tool_calls": assistant_calls},
                {"role": "tool", "tool_call_id": call_id, "name": "get_weather",
                 "content": json.dumps({"temperature_c": 24, "condition": "partly cloudy"})},
            ]
            turn2 = self._tool_loop(messages2, [WEATHER_TOOL])
            latency += turn2["latency_s"]
            content = turn2["content"].strip()
            checks2 = {
                "finish_reason_stop": turn2["finish_reason"] == "stop",
                "no_tool_calls": len(turn2["tool_calls"]) == 0,
                "mentions_temperature": "24" in content,
                "mentions_condition": "cloudy" in content.lower(),
            }
            passed = all(checks2.values())
            details["turn2"] = {
                "checks": checks2, "content": content,
                "finish_reason": turn2["finish_reason"], "usage": turn2["usage"],
            }
        return passed, details, {"latency_s": latency}

    def gate_multi_step(self):
        sys_prompt = (
            "First call get_user_city for user u-42. After you receive the city, call get_weather for that city. "
            "Then answer with the temperature."
        )
        messages = [{"role": "user", "content": sys_prompt}]
        tools = [USER_CITY_TOOL, WEATHER_TOOL]
        turn1 = self.chat(messages, tools=tools, tool_choice="auto", max_tokens=1024)
        def valid_city(args):
            return ascii_lower(args.get("user_id", "")) == "u-42"
        pass1, details1, tc1 = self._validate_tool_calls(turn1, "get_user_city", valid_city, expected_count=1)
        latency = turn1["latency_s"]
        details = {"turn1": details1, "turn2": None, "turn3": None}
        passed = pass1
        if pass1:
            call_id1 = tc1[0].get("id") or "call_user_city_1"
            messages2 = messages + [
                {"role": "assistant", "content": turn1["content"] or "", "tool_calls": [{
                    "id": call_id1, "type": "function",
                    "function": {"name": tc1[0]["function"]["name"], "arguments": tc1[0]["function"]["arguments"]},
                }]},
                {"role": "tool", "tool_call_id": call_id1, "name": "get_user_city",
                 "content": json.dumps({"city": "Recife"})},
            ]
            turn2 = self.chat(messages2, tools=tools, tool_choice="auto", max_tokens=1024)
            latency += turn2["latency_s"]
            def valid_weather(args):
                return ascii_lower(args.get("city", "")) == "recife" and args.get("units") in (None, "metric", "imperial")
            pass2, details2, tc2 = self._validate_tool_calls(turn2, "get_weather", valid_weather, expected_count=1)
            details["turn2"] = details2
            passed = pass1 and pass2
            if pass2:
                call_id2 = tc2[0].get("id") or "call_weather_2"
                messages3 = messages2 + [
                    {"role": "assistant", "content": turn2["content"] or "", "tool_calls": [{
                        "id": call_id2, "type": "function",
                        "function": {"name": tc2[0]["function"]["name"], "arguments": tc2[0]["function"]["arguments"]},
                    }]},
                    {"role": "tool", "tool_call_id": call_id2, "name": "get_weather",
                     "content": json.dumps({"temperature_c": 29, "condition": "sunny"})},
                ]
                turn3 = self.chat(messages3, tools=tools, tool_choice="auto", max_tokens=1024)
                latency += turn3["latency_s"]
                content = turn3["content"].strip()
                checks3 = {
                    "finish_reason_stop": turn3["finish_reason"] == "stop",
                    "no_tool_calls": len(turn3["tool_calls"]) == 0,
                    "mentions_temperature": "29" in content,
                }
                passed = pass1 and pass2 and all(checks3.values())
                details["turn3"] = {
                    "checks": checks3, "content": content,
                    "finish_reason": turn3["finish_reason"], "usage": turn3["usage"],
                }
            else:
                passed = False
        return passed, details, {"latency_s": latency}

    def gate_parallel_calls(self):
        prompt = (
            "Get the weather for Sao Paulo and for Tokyo in a single response. "
            "Use the get_weather tool once for each city, with units metric."
        )
        resp = self.chat([{"role": "user", "content": prompt}], tools=[WEATHER_TOOL],
                         tool_choice="auto", max_tokens=1024)
        def valid(args):
            return ascii_lower(args.get("city", "")) in ("sao paulo", "tokyo") and args.get("units") in (None, "metric", "imperial")
        passed, details, tc = self._validate_tool_calls(resp, "get_weather", valid, expected_count=2)
        cities = []
        for item in details["calls"]:
            if isinstance(item.get("arguments"), dict):
                cities.append(ascii_lower(item["arguments"].get("city", "")))
        checks = details["checks"]
        checks["cities_are_sao_paulo_and_tokyo"] = sorted(cities) == ["sao paulo", "tokyo"]
        passed = all(checks.values())
        return passed, details, {"latency_s": resp["latency_s"]}

    def gate_format_json(self):
        prompt = (
            'Return a JSON object with keys "status" (string "ok") and "count" (integer 42). '
            "Reply with only the JSON object: no markdown, no code fences, no extra text."
        )
        resp = self.chat([{"role": "user", "content": prompt}], max_tokens=512)
        content = resp["content"].strip()
        parsed = None
        try:
            parsed = json.loads(content)
        except Exception:
            parsed = None
        checks = {
            "finish_reason_stop": resp["finish_reason"] == "stop",
            "direct_json_no_prose": parsed is not None,
            "exact_value": parsed == {"status": "ok", "count": 42},
        }
        return all(checks.values()), {
            "checks": checks, "content": content, "parsed": parsed,
            "finish_reason": resp["finish_reason"], "usage": resp["usage"],
        }, {"latency_s": resp["latency_s"]}

    def gate_format_enum(self):
        prompt = (
            'Classify the sentiment of this review as exactly one word: positive, negative, or neutral. '
            'Review: "The setup was fast and everything worked on the first try." '
            "Reply with only the lowercase word."
        )
        resp = self.chat([{"role": "user", "content": prompt}], max_tokens=512)
        content = resp["content"].strip()
        checks = {
            "finish_reason_stop": resp["finish_reason"] == "stop",
            "exact_enum": content.lower() == "positive" and content == content.strip(),
        }
        return all(checks.values()), {
            "checks": checks, "content": content, "finish_reason": resp["finish_reason"],
            "usage": resp["usage"],
        }, {"latency_s": resp["latency_s"]}

    def gate_format_short(self):
        resp = self.chat([{"role": "user", "content": "What is 17 + 25? Reply with only the number."}],
                         max_tokens=512)
        content = resp["content"].strip()
        checks = {
            "finish_reason_stop": resp["finish_reason"] == "stop",
            "exact_answer": content == "42",
        }
        return all(checks.values()), {
            "checks": checks, "content": content, "finish_reason": resp["finish_reason"],
            "usage": resp["usage"],
        }, {"latency_s": resp["latency_s"]}

    def _build_needle_prompt(self, target_tokens, needle):
        chars = int(target_tokens * 4.5)
        lines, i, total = [], 0, 0
        while total < chars:
            line = f"[{i:05d}] LOG {LOG_TOPICS[i % len(LOG_TOPICS)]}"
            lines.append(line)
            total += len(line) + 1
            i += 1
        mid = len(lines) // 2
        lines.insert(mid, f"[{i:05d}] NOTE: the reference checksum for this log is {needle}.")
        body = "\n".join(lines)
        return (
            "You are given a long system log. Read it carefully and answer the question at the end.\n\n"
            + body
            + "\n\nQuestion: What is the reference checksum mentioned in the log? Reply with only the code."
        )

    def gate_needle(self, target_tokens, needle):
        prompt = self._build_needle_prompt(target_tokens, needle)
        resp = self.chat([{"role": "user", "content": prompt}], max_tokens=2048)
        content = resp["content"].strip()
        normalized = content.strip(" `\n\r\t\"'.") 
        checks = {
            "finish_reason_stop": resp["finish_reason"] == "stop",
            "exact_needle": normalized == needle,
        }
        details = {
            "checks": checks,
            "target_tokens": target_tokens,
            "prompt_tokens": resp["usage"].get("prompt_tokens"),
            "content": content,
            "finish_reason": resp["finish_reason"],
            "usage": resp["usage"],
        }
        return all(checks.values()), details, {"latency_s": resp["latency_s"], "prompt_tokens": resp["usage"].get("prompt_tokens")}

    def gate_stability(self):
        status, latency = http_json(self.host, self.port, "GET", "/status", timeout=self.args.timeout)
        memory = status.get("memory_actual") or {}
        checks = {
            "server_ready": status.get("ready") is True,
            "no_truncated_responses": self.truncated == 0,
            "memory_pressure_normal": status.get("memory_pressure") == "normal",
            "thermal_not_critical": status.get("thermal_state") not in ("critical", "serious"),
        }
        peak_gb = round(memory.get("peak_bytes", 0) / (1024 ** 3), 2) if memory.get("peak_bytes") else None
        return all(checks.values()), {
            "checks": checks,
            "memory_pressure": status.get("memory_pressure"),
            "thermal_state": status.get("thermal_state"),
            "peak_mem_gb": peak_gb,
            "truncated_responses": self.truncated,
        }, {"latency_s": latency}

    def run(self):
        self.run_gate("openai_compat", self.gate_openai_compat)
        self.run_gate("tool_calls_auto", self.gate_tool_auto)
        self.run_gate("tool_calls_required", self.gate_tool_required)
        self.run_gate("tool_restraint", self.gate_restraint)
        self.run_gate("tool_result_loop", self.gate_tool_result_loop)
        self.run_gate("multi_step_chained", self.gate_multi_step)
        self.run_gate("parallel_calls", self.gate_parallel_calls)
        self.run_gate("format_exact_json", self.gate_format_json)
        self.run_gate("format_exact_enum", self.gate_format_enum)
        self.run_gate("format_short_answer", self.gate_format_short)
        for size in self.args.needle_sizes:
            needle = NEEDLES.get(size, f"CHECK-{size}-NEEDLE")
            self.run_gate(f"needle_{size // 1000}k", lambda s=size, n=needle: self.gate_needle(s, n))
        self.run_gate("stability", self.gate_stability)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8000")
    ap.add_argument("--model", default="Shiftedx/Muse-Glimmer-1.5-30B-QAD-INT4-Vision-MLX")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--min-max-tokens", type=int, default=0,
                    help="Floor for every gate's max_tokens (reasoning models spend it on thinking)")
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--needle-sizes", type=lambda s: [int(x) for x in s.split(",")],
                    default=[8000, 32000, 128000])
    ap.add_argument("--json", default="")
    args = ap.parse_args()

    runner = Runner(args)
    runner.run()
    passed = sum(1 for r in runner.results if r["passed"])
    total = len(runner.results)
    failed = [r["name"] for r in runner.results if not r["passed"]]
    summary = {"passed": passed, "total": total, "failed": failed}
    print(json.dumps({"summary": summary}))
    if args.json:
        out = {
            "date": date.today().isoformat(),
            "model": args.model,
            "temperature": args.temperature,
            "min_max_tokens": args.min_max_tokens,
            "timeout_s": args.timeout,
            "needle_sizes": args.needle_sizes,
            "summary": summary,
            "gates": runner.results,
        }
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2, ensure_ascii=False)
        print(f"wrote {args.json}")


if __name__ == "__main__":
    main()
