#!/usr/bin/env python3
"""Run self-contained real tasks through OpenCode against the local Mac endpoint.

For each task and trial: copy the task fixture into a clean run directory, ask
OpenCode (build agent) to solve it with the given model, then apply the hidden
tests and grade pass/fail by unittest exit code. Records wall time, tokens and
diff size into a JSONL log.
"""
import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TASKS = HERE / "fixtures" / "real-tasks" / "tasks"
RUNS = ROOT / "scratch" / "real-tasks" / "runs"
CONFIG = ROOT / "scratch" / "opencode-local.json"
OPENCODE = Path(r"C:\Users\wakim\AppData\Local\Programs\node26\opencode.cmd")


def run_one(task_id: str, model_id: str, trial: int, timeout: int, log_path: Path, config: str) -> dict:
    src = TASKS / task_id
    slug = model_id.split("/")[-1].replace(".", "-")
    dest = RUNS / slug / task_id / f"trial-{trial}"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("tests_hidden", "prompt.md"))
    prompt = (src / "prompt.md").read_text(encoding="utf-8")

    env = dict(os.environ)
    env["OPENCODE_CONFIG"] = config
    env["LOCAL_MAC_API_KEY"] = "local"
    env["OPENCODE_DISABLE_AUTOUPDATE"] = "1"
    # --standalone uses a private server that inherits OPENCODE_CONFIG; the shared
    # background service does not pick up per-invocation provider config.
    cmd = [str(OPENCODE), "--standalone", "run", "--model", f"local-mac/{model_id}", "--auto", "--format", "json", prompt]

    t0 = time.perf_counter()
    proc = subprocess.Popen(cmd, cwd=dest, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    timed_out = False
    try:
        stdout, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        # A timed-out trial is a failed trial. Kill the whole tree: opencode.cmd
        # starts node, which would otherwise keep running and using the server.
        timed_out = True
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        else:
            proc.kill()
        stdout, _ = proc.communicate()
    elapsed = round(time.perf_counter() - t0, 1)

    # parse token usage and final text from opencode json events
    tokens_in = tokens_out = tokens_cache_read = tokens_reasoning = 0
    final_text = ""
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        part = ev.get("part") or {}
        if ev.get("type") == "text" and part.get("text"):
            final_text = part["text"]
        tok = part.get("tokens") or ev.get("tokens") or {}
        if isinstance(tok, dict):
            tokens_in += int(tok.get("input", 0) or 0)
            tokens_out += int(tok.get("output", 0) or 0)
            tokens_reasoning += int(tok.get("reasoning", 0) or 0)
            cache = tok.get("cache") or {}
            if isinstance(cache, dict):
                tokens_cache_read += int(cache.get("read", 0) or 0)

    # apply hidden tests and grade
    hidden_dst = dest / "tests_hidden"
    shutil.copytree(src / "tests_hidden", hidden_dst)
    test_file = next(hidden_dst.glob("*.py")).name
    grade = subprocess.run(
        [os.sys.executable, "-m", "unittest", "discover", "-s", "tests_hidden", "-p", "test_*.py", "-v"],
        cwd=dest, capture_output=True, text=True, timeout=120, encoding="utf-8", errors="replace",
    )
    passed = grade.returncode == 0 and not timed_out

    diff_files = []
    for p in sorted(dest.rglob("*.py")):
        rel = p.relative_to(dest).as_posix()
        if rel.startswith("tests_hidden/") or rel.startswith("tests/"):
            continue
        orig = src / rel
        new_text = p.read_text(encoding="utf-8", errors="replace")
        if not orig.exists() or orig.read_text(encoding="utf-8", errors="replace") != new_text:
            diff_files.append(rel)

    rec = {
        "task": task_id,
        "model": model_id,
        "trial": trial,
        "passed": passed,
        "timed_out": timed_out,
        "time_s": elapsed,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "tokens_cache_read": tokens_cache_read,
        "tokens_reasoning": tokens_reasoning,
        "changed_files": diff_files,
        "agent_exit": proc.returncode,
        "test_tail": (grade.stdout + "\n" + grade.stderr)[-1200:],
        "final_text_tail": final_text[-400:],
    }
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tasks", nargs="+", default=sorted(p.name for p in TASKS.iterdir() if p.is_dir()) if TASKS.exists() else [])
    ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--start-trial", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--log", required=True)
    ap.add_argument("--config", default=str(CONFIG))
    args = ap.parse_args()

    log_path = Path(args.log)
    done = set()
    if log_path.exists():  # resume: skip trials already recorded for this model
        for line in log_path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done.add((r["task"], r["model"], r["trial"]))
    for task in args.tasks:
        for trial in range(args.start_trial, args.start_trial + args.trials):
            if (task, args.model, trial) in done:
                continue
            rec = run_one(task, args.model, trial, args.timeout, log_path, args.config)
            print(f"{task} trial {trial}: passed={rec['passed']} time={rec['time_s']}s in={rec['tokens_in']} cache_read={rec['tokens_cache_read']} out={rec['tokens_out']} files={rec['changed_files']}", flush=True)


if __name__ == "__main__":
    main()