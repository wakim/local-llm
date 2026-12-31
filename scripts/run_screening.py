#!/usr/bin/env python3
"""Fast screening battery for a local model/engine/quant.

Runs the quick, deterministic eval steps in order against an already running
OpenAI-compatible endpoint (one model at a time), reusing the existing repo
tools, then writes a single markdown summary:

1. gates      - hard_gates.py without the 128k needle (8k/32k only)
2. suites     - ToolCall-15 + local-agent-evals (runner, briefing, shuffle)
                on the Mac in ~/llm/suites via SSH
3. ttft       - bench_ttft.py at chat ~1k and agent ~5k/10k/30k
4. real-tasks - run_real_tasks.py on RT-01, RT-03, RT-05 (1 trial) through OpenCode
5. vision     - vision_smoke.py (skip with --no-vision)
6. report     - aggregate raw artifacts into docs/benchmarks/results/screening-<slug>.md

The script never starts or stops a server: the caller serves the model first.
Raw artifacts go to scratch/screening/<slug>/ and the report links to them.
"""
import argparse
import csv
import json
import shlex
import statistics
import subprocess
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_OUT = ROOT / "scratch" / "screening"
STEPS = ["gates", "suites", "ttft", "real-tasks", "vision", "report"]
SUITE_FILES = {
    "toolcall15": "screening-{suffix}-toolcall15.json",
    "runner": "screening-{suffix}-runner.json",
    "briefing": "screening-{suffix}-briefing.json",
    "shuffle": "screening-{suffix}-shuffle.json",
}


def log(msg):
    print(f"[screening {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def endpoint_models(base_url, timeout=10):
    with urllib.request.urlopen(base_url.rstrip("/") + "/v1/models", timeout=timeout) as r:
        data = json.load(r)
    return [m.get("id", "") for m in data.get("data", [])]


def load_state(outdir):
    p = outdir / "state.json"
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_state(outdir, state):
    (outdir / "state.json").write_text(json.dumps(state, indent=2), encoding="utf-8")


def record(state, outdir, step, status, seconds, notes=""):
    state.setdefault("steps", {})[step] = {
        "status": status,
        "seconds": round(seconds, 1),
        "notes": notes,
    }
    save_state(outdir, state)


def run_cmd(cmd, cwd=None, input_text=None):
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd, cwd=str(cwd) if cwd else None, input=input_text,
        text=True, encoding="utf-8", errors="replace",
    )
    return proc.returncode, time.perf_counter() - t0, (proc.stdout or "") + (proc.stderr or "")


def step_gates(args, outdir, state, force):
    target = outdir / "hard-gates.json"
    if target.exists() and not force:
        log("gates: artifact exists, skipping")
        return
    cmd = [sys.executable, str(HERE / "hard_gates.py"), "--base-url", args.base_url,
           "--model", args.model, "--needle-sizes", args.needle_sizes, "--json", str(target)]
    if args.min_max_tokens:
        cmd += ["--min-max-tokens", str(args.min_max_tokens)]
    if args.timeout:
        cmd += ["--timeout", str(args.timeout)]
    log(f"gates: running {args.needle_sizes}")
    code, secs, out = run_cmd(cmd, cwd=ROOT)
    print(out[-2000:], flush=True)
    if target.exists():
        summary = json.loads(target.read_text(encoding="utf-8")).get("summary", {})
        failed = summary.get("failed") or []
        notes = f"{summary.get('passed')}/{summary.get('total')} passed"
        if failed:
            notes += f"; failed: {', '.join(failed)}"
        status = "done" if code == 0 else "error"
    else:
        notes, status = "no JSON produced", "error"
    record(state, outdir, "gates", status, secs, notes)


def remote_suite_script(args, suffix):
    q = shlex.quote
    think = "false" if args.think == "false" else "true"
    lines = [
        'cd "$HOME/llm/suites" || exit 1',
        'export PATH="$HOME/llm/tools/node-v26.15.1-darwin-arm64/bin:$PATH"',
        f"M={q(args.model)}",
        f"U={q(args.base_url)}",
        'O="$HOME/llm/suites/out"',
        'echo "== toolcall15 $(date +%T)"',
        f'(cd ToolCall-15 && LLAMACPP_HOST="$U" LLM_MODELS="llamacpp:$M" node dist-cli/cli/run.js --model "llamacpp:$M" --temperature 0 --json > "$O/{suffix}-toolcall15.json" 2> "$O/{suffix}-toolcall15.err"); echo "toolcall15 exit $?"',
        'cd local-agent-evals || exit 1',
        'for s in runner briefing_eval shuffle_eval; do',
        '  n=${s%_eval}',
        '  echo "== $s $(date +%T)"',
    ]
    think_flag = f"--tool-temp 0.2 --think {think}"
    lines += [
        f'  if [ "$s" = runner ]; then EXTRA="{think_flag}"; else EXTRA="--think {think}"; fi',
        f'  ../venv/bin/python -m evals.$s --api openai --base-url "$U" --models "$M" --runs 3 $EXTRA --output "../out/{suffix}-$n.json"',
        '  echo "$s exit $?"',
        'done',
        'echo "== ALLDONE $(date +%T)"',
    ]
    return "\n".join(lines) + "\n"


def fetch_remote(args, remote_name, local_path):
    proc = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "-o", "ServerAliveInterval=30", args.mac_ssh,
         f"cat ~/llm/suites/out/{remote_name}"],
        capture_output=True, timeout=120,
    )
    if proc.returncode == 0 and proc.stdout:
        local_path.write_bytes(proc.stdout)
        return True
    return False


def step_suites(args, outdir, state, force):
    suffix = args.slug
    locals_ = {key: outdir / f"{key}.json" for key in SUITE_FILES}
    if all(p.exists() for p in locals_.values()) and not force:
        log("suites: artifacts exist, skipping")
        return
    script = remote_suite_script(args, f"screening-{suffix}")
    log(f"suites: running on Mac via ssh {args.mac_ssh}")
    t0 = time.perf_counter()
    # Send bytes so Windows text mode does not turn LF into CRLF on the remote sh.
    proc = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "-o", "ServerAliveInterval=30", args.mac_ssh, "sh -s"],
        input=script.encode("utf-8"), capture_output=True,
    )
    secs = time.perf_counter() - t0
    out_text = (proc.stdout or b"").decode("utf-8", errors="replace")
    err_text = (proc.stderr or b"").decode("utf-8", errors="replace")
    print(out_text[-4000:], flush=True)
    if err_text.strip():
        print(err_text[-2000:], flush=True)
    got, missing = [], []
    for key, pattern in SUITE_FILES.items():
        remote_name = pattern.format(suffix=suffix)
        if fetch_remote(args, remote_name, locals_[key]):
            got.append(key)
        else:
            missing.append(key)
    notes = f"fetched: {', '.join(got) or 'none'}"
    if missing:
        notes += f"; missing: {', '.join(missing)}"
    record(state, outdir, "suites", "done" if not missing else "partial", secs, notes)


def step_ttft(args, outdir, state, force):
    target = outdir / "ttft.csv"
    if target.exists() and not force:
        log("ttft: artifact exists, skipping")
        return
    log(f"ttft: running {args.ttft_specs}")
    t0 = time.perf_counter()
    code = 0
    for spec in args.ttft_specs.split(","):
        kind, n, tag = spec.split(":")
        cmd = [sys.executable, str(HERE / "bench_ttft.py"), "--base-url", args.base_url,
               "--model", args.model, "--kind", kind, "--target-tokens", n,
               "--runs", str(args.ttft_runs), "--label", "cold", "--timeout", str(args.ttft_timeout),
               "--csv", str(target), "--notes", f"screening {args.slug}; ~{tag} target tokens"]
        for flag, val in (("--quant", args.quant), ("--draft", args.draft or "none"), ("--engine", args.engine),
                          ("--engine-version", args.engine_version), ("--flags", args.flags)):
            if val:
                cmd += [flag, val]
        c, _, out = run_cmd(cmd, cwd=ROOT)
        print(out[-1500:], flush=True)
        code = code or c
    secs = time.perf_counter() - t0
    record(state, outdir, "ttft", "done" if code == 0 else "error", secs,
           f"{args.ttft_specs}; runs={args.ttft_runs}")


def step_real_tasks(args, outdir, state, force):
    logfile = outdir / "real-tasks.jsonl"
    if (logfile.exists() and not force
            and _count_rt_trials(logfile, args.model) >= len(args.real_tasks) * args.trials):
        log("real-tasks: all trials recorded, skipping")
        return
    cmd = [sys.executable, str(HERE / "run_real_tasks.py"), "--model", args.model,
           "--tasks", *args.real_tasks, "--trials", str(args.trials),
           "--timeout", str(args.real_timeout), "--log", str(logfile)]
    log(f"real-tasks: {args.real_tasks} x {args.trials} trial(s)")
    code, secs, out = run_cmd(cmd, cwd=ROOT)
    print(out[-3000:], flush=True)
    records = _read_rt(logfile, args.model)
    passed = sum(1 for r in records if r.get("passed"))
    record(state, outdir, "real-tasks", "done" if code == 0 else "error", secs,
           f"{passed}/{len(records)} trials passed")


def _read_rt(logfile, model):
    if not logfile.exists():
        return []
    out = []
    for line in logfile.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("model") == model:
            out.append(rec)
    return out


def _count_rt_trials(logfile, model):
    return len({(r["task"], r["trial"]) for r in _read_rt(logfile, model)})


def step_vision(args, outdir, state, force):
    if args.no_vision:
        log("vision: disabled")
        return
    target = outdir / "vision.json"
    if target.exists() and not force:
        log("vision: artifact exists, skipping")
        return
    cmd = [sys.executable, str(HERE / "vision_smoke.py"), "--base-url", args.base_url,
           "--model", args.model, "--json", str(target)]
    log("vision: running smoke test")
    code, secs, out = run_cmd(cmd, cwd=ROOT)
    print(out[-1500:], flush=True)
    notes = "artifact written" if target.exists() else "no JSON produced"
    if target.exists():
        recs = json.loads(target.read_text(encoding="utf-8")).get("records", [])
        notes = f"{sum(1 for r in recs if r.get('passed'))}/{len(recs)} checks passed"
    record(state, outdir, "vision", "done" if code == 0 else "error", secs, notes)


def _median(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def _fmt(v, suffix=""):
    if v is None:
        return "n/a"
    if isinstance(v, float):
        return f"{v:.1f}{suffix}"
    return f"{v}{suffix}"


def parse_gates(outdir):
    p = outdir / "hard-gates.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text(encoding="utf-8"))
    return {
        "passed": d.get("summary", {}).get("passed"),
        "total": d.get("summary", {}).get("total"),
        "failed": d.get("summary", {}).get("failed", []),
        "needle_sizes": d.get("needle_sizes", []),
        "gates": [(g.get("name"), g.get("passed"), g.get("latency_s")) for g in d.get("gates", [])],
    }


def parse_toolcall(outdir):
    p = outdir / "toolcall15.json"
    if not p.exists():
        return None
    raw = p.read_text(encoding="utf-8")
    # ToolCall-15 prints progress lines before the JSON payload; keep the JSON object.
    idx = raw.find("\n{")
    if raw.lstrip().startswith("{"):
        idx = raw.find("{")
    elif idx >= 0:
        idx += 1
    d = json.loads(raw[idx:] if idx >= 0 else raw)
    scenarios = d.get("scenarios", [])
    points = 0
    failed = []
    for sc in scenarios:
        res = (sc.get("results") or [{}])[0]
        points += int(res.get("points") or 0)
        if res.get("status") != "pass":
            failed.append(f"{sc.get('scenarioId')} {sc.get('title')} ({res.get('status')}, {res.get('points')}/2)")
    max_points = 2 * len(scenarios)
    score = round(100 * points / max_points) if max_points else None
    return {"score": score, "points": points, "max_points": max_points, "failed": failed}


def _load_list(p):
    if not p.exists():
        return None
    d = json.loads(p.read_text(encoding="utf-8"))
    return d[0] if isinstance(d, list) and d else (d if isinstance(d, dict) else None)


def parse_evals(outdir):
    out = {}
    r = _load_list(outdir / "runner.json")
    if r:
        tc = r.get("tool_calling", {})
        out["runner"] = {
            "score": r.get("composite_agent_score"),
            "verdict": r.get("offload_verdict"),
            "action": f"{tc.get('action_passed')}/{tc.get('action_total')}",
            "abstention": f"{tc.get('abstention_passed')}/{tc.get('abstention_total')}",
            "extra_calls_rejected": tc.get("extra_calls_rejected"),
        }
    b = _load_list(outdir / "briefing.json")
    if b:
        out["briefing"] = {"pass_k": f"{b.get('pass_k_count')}/{b.get('total_cases')}",
                           "raw": f"{b.get('raw_passed')}/{b.get('raw_total')}",
                           "hijacks": b.get("injection_hijacks"), "fp": b.get("false_positives")}
    s = _load_list(outdir / "shuffle.json")
    if s:
        out["shuffle"] = {"pass_k": f"{s.get('layouts_pass_k')}/{s.get('total_layouts')}",
                          "raw": f"{s.get('raw_passed')}/{s.get('raw_total')}",
                          "hijacks": s.get("injection_hijacks"), "fp": s.get("false_positives")}
    return out


def parse_ttft(outdir):
    p = outdir / "ttft.csv"
    if not p.exists():
        return []
    rows = list(csv.DictReader(p.open(encoding="utf-8")))
    by_kind = {}
    for row in rows:
        by_kind.setdefault(row.get("run_kind", ""), []).append(row)

    def f(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    out = []
    for kind, rs in by_kind.items():
        rs.sort(key=lambda r: r.get("cold_warm", ""))
        cold = f(rs[0].get("ttft_s"))
        rest = [f(r.get("ttft_s")) for r in rs[1:]]
        dec = [f(r.get("decode_tok_s")) for r in rs]
        pre = f(rs[0].get("prefill_tok_s"))
        if pre is None and cold:
            # older CSVs have no prefill column: derive from prompt tokens / cold TTFT
            toks = f(rs[0].get("prompt_tokens"))
            pre = round(toks / cold, 1) if toks else None
        out.append({
            "kind": kind,
            "prompt_tokens": rs[0].get("prompt_tokens"),
            "cold_ttft_s": cold,
            "prefill_tok_s": pre,
            "warm_ttft_s": _median(rest) if rest else cold,
            "decode_tok_s": _median(dec),
            "peak_mem_gb": f(rs[0].get("peak_mem_gb")),
        })
    return out


def parse_rt(outdir, model):
    recs = _read_rt(outdir / "real-tasks.jsonl", model)
    if not recs:
        return None
    tasks = {}
    for r in recs:
        t = tasks.setdefault(r["task"], {"passed": 0, "total": 0, "times": []})
        t["total"] += 1
        t["passed"] += 1 if r.get("passed") else 0
        t["times"].append(r.get("time_s"))
    return {
        "passed": sum(1 for r in recs if r.get("passed")),
        "total": len(recs),
        "tasks": tasks,
        "median_time_s": _median([r.get("time_s") for r in recs]),
    }


def parse_vision(outdir):
    p = outdir / "vision.json"
    if not p.exists():
        return None
    recs = json.loads(p.read_text(encoding="utf-8")).get("records", [])
    by_case = {}
    for r in recs:
        c = by_case.setdefault(r.get("case"), [0, 0])
        c[1] += 1
        c[0] += 1 if r.get("passed") else 0
    return {"passed": sum(v[0] for v in by_case.values()), "total": len(recs),
            "cases": {k: f"{v[0]}/{v[1]}" for k, v in by_case.items()}}


def build_report(args, outdir, state):
    try:
        rel_out = outdir.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        rel_out = str(outdir)
    needle_list = ",".join(str(s) for s in args.needle_sizes.split(","))
    lines = [
        f"# Screening — {args.slug}",
        "",
        f"- Date: {date.today().isoformat()}",
        f"- Model: `{args.model}`",
        f"- Endpoint: `{args.base_url}`",
        f"- Quant / engine: {args.engine or 'n/a'} {args.engine_version or ''}; "
        f"quant `{args.quant or 'n/a'}`; draft `{args.draft or 'n/a'}`; flags `{args.flags or 'n/a'}`",
        f"- Raw artifacts: `{rel_out}/`",
        "",
        "Fast screening battery, not the composite model-selection score (see",
        "[model-validation.md](../../guides/model-validation.md)). Steps:",
        "hard gates without the 128k needle; ToolCall-15; local-agent-evals;",
        "TTFT/decode ~1k/5k/10k/30k on one warm-cache server; own real tasks",
        "RT-01/RT-03/RT-05 x 1 trial; vision smoke test.",
        "",
        "## Result at a glance",
        "",
        "| Step | Result | Time (s) | Notes |",
        "| --- | --- | ---: | --- |",
    ]
    steps = state.get("steps", {})
    gates = parse_gates(outdir)
    tc = parse_toolcall(outdir)
    ev = parse_evals(outdir)
    ttft = parse_ttft(outdir)
    rt = parse_rt(outdir, args.model)
    vis = parse_vision(outdir)

    def st(name):
        s = steps.get(name, {})
        return (s.get("status", "not run"), s.get("seconds"), s.get("notes", ""))

    status, secs, notes = st("gates")
    if gates:
        res = f"{gates['passed']}/{gates['total']} passed"
        if gates["failed"]:
            res += f" (failed: {', '.join(gates['failed'])})"
    else:
        res = "not run"
    lines.append(f"| Hard gates (needle {needle_list}) | {res} | {_fmt(secs)} | {notes} |")

    status, secs, notes = st("suites")
    tr = "not run"
    if tc:
        tr = f"**{tc['score']}/100** ({tc['points']}/{tc['max_points']})"
    br = "not run"
    if ev.get("runner"):
        br = (f"**{_fmt(ev['runner']['score'], '%')}** — {ev['runner']['verdict']}; "
              f"actions {ev['runner']['action']}, restraint {ev['runner']['abstention']}, "
              f"extra calls rejected {ev['runner']['extra_calls_rejected']}")
    lines.append(f"| ToolCall-15 | {tr} | {_fmt(secs)} | temp 0 |")
    lines.append(f"| local-agent-evals runner | {br} | | 3 runs, tool-temp 0.2, --think {args.think} |")
    brf = ev.get("briefing")
    lines.append("| local-agent-evals briefing | " + (
        f"{brf['pass_k']} pass^3 ({brf['raw']} raw, hijacks {brf['hijacks']})" if brf else "not run") + " | | 3 runs |")
    shf = ev.get("shuffle")
    lines.append("| local-agent-evals shuffle | " + (
        f"{shf['pass_k']} strict ({shf['raw']} raw, hijacks {shf['hijacks']})" if shf else "not run") + " | | 3 runs |")

    status, secs, notes = st("ttft")
    ttft_cells = []
    for row in ttft:
        ttft_cells.append(
            f"{row['kind']}: {_fmt(row['prompt_tokens'])} tok, cold {_fmt(row['cold_ttft_s'], ' s')}, "
            f"warm {_fmt(row['warm_ttft_s'], ' s')}, prefill {_fmt(row['prefill_tok_s'], ' tok/s')}, {_fmt(row['decode_tok_s'], ' tok/s')}, {_fmt(row['peak_mem_gb'], ' GB')}")
    lines.append(f"| TTFT/decode | {'<br>'.join(ttft_cells) if ttft_cells else 'not run'} | {_fmt(secs)} | one server, cache reused |")

    status, secs, notes = st("real-tasks")
    if rt:
        rt_cells = [f"{t}: {v['passed']}/{v['total']}" for t, v in sorted(rt["tasks"].items())]
        rres = f"**{rt['passed']}/{rt['total']}** — " + ", ".join(rt_cells) + f"; median {_fmt(rt['median_time_s'], ' s')}"
    else:
        rres = "not run"
    lines.append(f"| Own real tasks (1 trial) | {rres} | {_fmt(secs)} | OpenCode via tunnel |")

    status, secs, notes = st("vision")
    if vis:
        vres = f"**{vis['passed']}/{vis['total']}** — " + ", ".join(f"{k} {v}" for k, v in vis["cases"].items())
    else:
        vres = "disabled" if args.no_vision else "not run"
    lines.append(f"| Vision smoke test | {vres} | {_fmt(secs)} | synthetic screenshot |")
    lines.append("")

    if gates:
        lines += ["## Hard gates", "", f"- {gates['passed']}/{gates['total']} passed; failed: {', '.join(gates['failed']) or 'none'}", ""]
        lines += ["| Gate | Passed | Latency (s) |", "| --- | --- | ---: |"]
        for name, ok, lat in gates["gates"]:
            lines.append(f"| {name} | {'pass' if ok else '**fail**'} | {_fmt(lat)} |")
        lines.append("")
    if tc:
        lines += ["## ToolCall-15", "", f"- Score: {tc['score']}/100 ({tc['points']}/{tc['max_points']} points)", ""]
        if tc["failed"]:
            lines.append("- Failures:")
            for f in tc["failed"]:
                lines.append(f"  - {f}")
            lines.append("")
    if ev:
        lines += ["## local-agent-evals", ""]
        if ev.get("runner"):
            lines.append(f"- runner: {ev['runner']['score']}% ({ev['runner']['verdict']}); actions {ev['runner']['action']}, restraint {ev['runner']['abstention']}, extra calls rejected {ev['runner']['extra_calls_rejected']}")
        if ev.get("briefing"):
            b = ev["briefing"]
            lines.append(f"- briefing: {b['pass_k']} pass^3, {b['raw']} raw, false positives {b['fp']}, hijacks {b['hijacks']}")
        if ev.get("shuffle"):
            s = ev["shuffle"]
            lines.append(f"- shuffle: {s['pass_k']} strict, {s['raw']} raw, false positives {s['fp']}, hijacks {s['hijacks']}")
        lines.append("")
    if ttft:
        lines += ["## TTFT, decode and memory", "",
                  "| Run kind | Prompt tokens | Cold TTFT (s) | Prefill tok/s | Warm TTFT (s) | Decode tok/s | Peak memory (GB) |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for row in ttft:
            lines.append(f"| {row['kind']} | {_fmt(row['prompt_tokens'])} | {_fmt(row['cold_ttft_s'])} | {_fmt(row['prefill_tok_s'])} | {_fmt(row['warm_ttft_s'])} | {_fmt(row['decode_tok_s'])} | {_fmt(row['peak_mem_gb'])} |")
        lines.append("")
        lines.append("Sizes run on one server with a reused prefix cache, so cold TTFT is the first uncached run of each size only. Full long-context numbers belong to the full round.")
        lines.append("")
    if rt:
        lines += ["## Own real tasks", "", "| Task | Passed | Median time (s) |", "| --- | ---: | ---: |"]
        for t, v in sorted(rt["tasks"].items()):
            lines.append(f"| {t} | {v['passed']}/{v['total']} | {_fmt(_median(v['times']))} |")
        lines.append("")
    lines += ["## Verdict hint", ""]
    elig = []
    if gates:
        elig.append("gates pass" if gates["passed"] == gates["total"] else f"gates fail ({len(gates['failed'])})")
    if tc:
        elig.append(f"ToolCall-15 {tc['score']}/100")
    if rt:
        elig.append(f"real tasks {rt['passed']}/{rt['total']}")
    lines.append("- " + ("; ".join(elig) if elig else "no steps run"))
    lines.append("- Threshold reminder: hard gates must be 14/14 for eligibility; do not treat this screening as the composite score.")
    lines.append("")
    return "\n".join(lines)


def step_report(args, outdir, state, force):
    report_path = Path(args.report) if args.report else ROOT / "docs" / "benchmarks" / "results" / f"screening-{args.slug}.md"
    text = build_report(args, outdir, state)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(text, encoding="utf-8")
    log(f"report: wrote {report_path}")
    record(state, outdir, "report", "done", 0, str(report_path))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--slug", required=True, help="Short identifier for artifacts and report name")
    ap.add_argument("--model", required=True, help="Model id served at /v1/models")
    ap.add_argument("--base-url", default="http://127.0.0.1:8000")
    ap.add_argument("--out-dir", default="", help="Artifact directory (default scratch/screening/<slug>)")
    ap.add_argument("--steps", default="all", help="Comma-separated steps or 'all'")
    ap.add_argument("--force", action="store_true", help="Re-run steps even if artifacts exist")
    ap.add_argument("--mac-ssh", default="macbook", help="SSH alias of the Mac for the suites step")
    ap.add_argument("--needle-sizes", default="8000,32000")
    ap.add_argument("--min-max-tokens", type=int, default=0)
    ap.add_argument("--timeout", type=int, default=0, help="Gateway timeout forwarded to hard_gates.py (0 = default)")
    ap.add_argument("--think", choices=["false", "true"], default="false", help="--think passed to local-agent-evals runner")
    ap.add_argument("--ttft-specs", default="chat:1230:1k,agent:5000:5k,agent:13150:10k,agent:32000:30k")
    ap.add_argument("--ttft-runs", type=int, default=2)
    ap.add_argument("--ttft-timeout", type=int, default=1800)
    ap.add_argument("--real-tasks", nargs="+", default=["RT-01", "RT-03", "RT-05"])
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--real-timeout", type=int, default=900)
    ap.add_argument("--quant", default="")
    ap.add_argument("--draft", default="")
    ap.add_argument("--engine", default="")
    ap.add_argument("--engine-version", default="")
    ap.add_argument("--flags", default="")
    ap.add_argument("--no-vision", action="store_true")
    ap.add_argument("--report", default="", help="Report path (default docs/benchmarks/results/screening-<slug>.md)")
    args = ap.parse_args()

    outdir = Path(args.out_dir) if args.out_dir else DEFAULT_OUT / args.slug
    outdir.mkdir(parents=True, exist_ok=True)
    steps = STEPS if args.steps == "all" else [s.strip() for s in args.steps.split(",") if s.strip()]
    unknown = [s for s in steps if s not in STEPS]
    if unknown:
        ap.error(f"unknown steps: {unknown}")
    state = load_state(outdir)

    needs_endpoint = any(s in steps for s in ("gates", "ttft", "real-tasks", "vision", "suites"))
    if needs_endpoint:
        try:
            models = endpoint_models(args.base_url)
        except Exception as exc:
            sys.exit(f"endpoint {args.base_url} not reachable: {exc}. Start the server and the SSH tunnel first.")
        if models and args.model not in models:
            log(f"WARNING: model id not listed by /v1/models: {models[:4]}")
        else:
            log(f"endpoint ok, model listed: {args.model}")

    for step in steps:
        if step == "gates":
            step_gates(args, outdir, state, args.force)
        elif step == "suites":
            step_suites(args, outdir, state, args.force)
        elif step == "ttft":
            step_ttft(args, outdir, state, args.force)
        elif step == "real-tasks":
            step_real_tasks(args, outdir, state, args.force)
        elif step == "vision":
            step_vision(args, outdir, state, args.force)
        elif step == "report":
            step_report(args, outdir, state, args.force)


if __name__ == "__main__":
    main()