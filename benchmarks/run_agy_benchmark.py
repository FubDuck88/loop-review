#!/usr/bin/env python3
"""Zero-dependency Antigravity CLI (`agy`) benchmark runner for loop-review.

Designed for Google AI Pro / Ultra subscribers running Antigravity CLI (`agy`)
locally with their cached Google login (no separate API key required).

Captures exact server-reported token counts from `agy --output-format stream-json`
(`input_tokens`, `output_tokens`, `thinking_tokens`, `cache_read_tokens`,
`total_tokens`) for the Chair session AND parses any spawned subagent `log_uri`
JSONL transcripts when available on disk so subagent tokens are never missed.

Usage:
    # 1. Check available model slugs on your Gemini subscription:
    agy models

    # 2. Run a 1-trial pilot across all 4 conditions on Mode A & Mode B:
    python3 benchmarks/run_agy_benchmark.py --model gemini-4-neon-high --trials 1

    # 3. Validate parser logic without calling `agy`:
    python3 benchmarks/run_agy_benchmark.py --dry-run
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, asdict
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional


REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES_DIR = REPO_ROOT / "benchmarks" / "fixtures"

USAGE_KEYS = (
    "input_tokens",
    "output_tokens",
    "thinking_tokens",
    "cache_read_tokens",
    "total_tokens",
)


def empty_usage() -> Dict[str, int]:
    return {k: 0 for k in USAGE_KEYS}


def add_usage(dst: Dict[str, int], src: Optional[Dict[str, Any]]) -> None:
    if not isinstance(src, dict):
        return
    for k in USAGE_KEYS:
        val = src.get(k, 0)
        if isinstance(val, (int, float)):
            dst[k] += int(val)


def _strip_file_uri(uri: str) -> Optional[Path]:
    if not uri:
        return None
    if uri.startswith("file://"):
        return Path(uri[len("file://") :])
    if "://" in uri:
        return None
    return Path(uri)


def parse_subagent_log_usage(log_uri: str) -> Dict[str, int]:
    """Best-effort sum of token usage from a local subagent JSONL transcript."""
    totals = empty_usage()
    path = _strip_file_uri(log_uri)
    if path is None or not path.exists():
        return totals
    seen_step_ids = set()
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        raw = raw.strip()
        if not raw or not raw.startswith("{"):
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        # Handle both stream-json envelopes and raw transcript lines safely
        step_id = obj.get("step_index") or obj.get("id") or obj.get("uuid")
        usage = obj.get("usage")
        if usage is None and isinstance(obj.get("step_update"), dict):
            step_id = obj["step_update"].get("step_index", step_id)
            usage = obj["step_update"].get("usage")
        if usage is None and isinstance(obj.get("result"), dict):
            # Prefer terminal cumulative result if present
            res_usage = empty_usage()
            add_usage(res_usage, obj["result"].get("usage"))
            if res_usage["total_tokens"] > 0:
                return res_usage
        if isinstance(usage, dict):
            dedup_key = (step_id, usage.get("input_tokens"), usage.get("output_tokens"), usage.get("total_tokens"))
            if dedup_key in seen_step_ids:
                continue
            seen_step_ids.add(dedup_key)
            add_usage(totals, usage)
    return totals


def parse_stream_json(ndjson_text: str) -> Dict[str, Any]:
    """Parse `agy --output-format stream-json` output into response, usage & subagents."""
    chair_usage = empty_usage()
    step_usages: List[Dict[str, Any]] = []
    subagents: List[Dict[str, Any]] = []
    response_text = ""
    status = "UNKNOWN"
    error_msg = ""
    duration_seconds = 0.0
    conversation_id = ""
    num_turns = 0

    for line in ndjson_text.splitlines():
        line = line.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue

        etype = ev.get("event")
        if etype == "init":
            conversation_id = ev.get("conversation_id", conversation_id)
        elif etype == "step_update":
            su = ev.get("step_update") or {}
            if su.get("state") == "DONE":
                if isinstance(su.get("usage"), dict):
                    step_usages.append({
                        "step_index": su.get("step_index"),
                        "step_type": su.get("step_type"),
                        "tool_name": su.get("tool_name"),
                        "duration_seconds": su.get("duration_seconds", 0.0),
                        "usage": {k: int(su["usage"].get(k, 0)) for k in USAGE_KEYS},
                    })
                sinfo = su.get("subagent_info")
                if isinstance(sinfo, dict) and isinstance(sinfo.get("subagents"), list):
                    for sa in sinfo["subagents"]:
                        if isinstance(sa, dict):
                            subagents.append({
                                "role": sa.get("role", ""),
                                "type_name": sa.get("type_name", ""),
                                "conversation_id": sa.get("conversation_id", ""),
                                "log_uri": sa.get("log_uri", ""),
                            })
        elif etype == "result":
            res = ev.get("result") or {}
            conversation_id = res.get("conversation_id", conversation_id)
            status = res.get("status", status)
            response_text = res.get("response", response_text)
            error_msg = res.get("error", "")
            duration_seconds = float(res.get("duration_seconds", 0.0))
            num_turns = int(res.get("num_turns", 0))
            chair_usage = empty_usage()
            add_usage(chair_usage, res.get("usage"))

    # Aggregate any local subagent transcript usage if log_uri is readable
    subagent_usage = empty_usage()
    subagent_logs_parsed = 0
    seen_sa_ids = set()
    unique_subagents = []
    for sa in subagents:
        cid = sa.get("conversation_id") or sa.get("log_uri")
        if cid and cid in seen_sa_ids:
            continue
        if cid:
            seen_sa_ids.add(cid)
        sa_u = parse_subagent_log_usage(sa.get("log_uri", ""))
        if sa_u["total_tokens"] > 0:
            subagent_logs_parsed += 1
            add_usage(subagent_usage, sa_u)
        sa["parsed_usage"] = sa_u
        unique_subagents.append(sa)

    combined_usage = empty_usage()
    add_usage(combined_usage, chair_usage)
    add_usage(combined_usage, subagent_usage)

    return {
        "conversation_id": conversation_id,
        "status": status,
        "error": error_msg,
        "duration_seconds": duration_seconds,
        "num_turns": num_turns,
        "response": response_text,
        "chair_usage": chair_usage,
        "subagent_usage": subagent_usage,
        "subagent_logs_parsed": subagent_logs_parsed,
        "combined_usage": combined_usage,
        "step_usages": step_usages,
        "subagents": unique_subagents,
    }


def stage_fixture(fixture_name: str, version: str, dest: Path) -> List[Path]:
    """Copy ONLY the blind fixture files (never ground_truth.json) into dest."""
    dest.mkdir(parents=True, exist_ok=True)
    base = FIXTURES_DIR / fixture_name
    copied: List[Path] = []
    if fixture_name == "mode_a_thermal_lab":
        for src in [base / "rubric.md", *(base / version).iterdir()]:
            if src.is_file():
                out = dest / src.name
                shutil.copy2(src, out)
                copied.append(out)
    elif fixture_name == "mode_b_token_bucket":
        rfc = base / "v1" / "RFC-007-rate-limiter.md"
        if rfc.is_file():
            out = dest / rfc.name
            shutil.copy2(rfc, out)
            copied.append(out)
        for src in (base / version).iterdir():
            if src.is_file() and src.name != "RFC-007-rate-limiter.md":
                out = dest / src.name
                shutil.copy2(src, out)
                copied.append(out)
    else:
        raise ValueError(f"Unknown fixture: {fixture_name}")
    return sorted(copied)


def build_prompt(condition: str, fixture_name: str, staged_dir: Path, staged_files: List[Path]) -> str:
    file_list = ", ".join(f"`{p}`" for p in staged_files)
    target_desc = (
        "`report.md` against `rubric.md`, `raw_thermocouple.csv`, and `daq.log`"
        if fixture_name == "mode_a_thermal_lab"
        else "`rate_limiter.py` and `test_rate_limiter.py` against `RFC-007-rate-limiter.md`"
    )
    scope_guard = (
        f"Inspect ONLY these staged files directly using file-reading tools (avoid unnecessary shell commands): {file_list}. "
        f"Do NOT inspect parent directories or edit any files. "
        "Do not ask clarifying questions; use the workspace rubric/RFC directly and output your full review in the final response."
    )
    if condition == "Single-Pass":
        return (
            f"Perform a thorough single-pass review of {target_desc}. {scope_guard} "
            "Provide an overall score/verdict, prioritized findings with exact file/line evidence, and key fixes."
        )
    if condition == "Inline Roleplay":
        return (
            f"Act inline (in a single context, without spawning subagents) as two contrasting reviewers "
            f"(Strict Skeptic and Pragmatic Practitioner) reviewing {target_desc}, debate any disagreements, "
            f"and produce a final moderated score/verdict and prioritized fix list. {scope_guard}"
        )
    if condition == "loop-review Quick":
        return (
            f"Run a quick `loop-review` (using the `loop-review` skill, capped at 0-1 moderation round "
            f"while still spawning parallel blind read-only reviewers) on {target_desc}. {scope_guard}"
        )
    if condition == "loop-review Full (v1.1)":
        return (
            f"Run a full `loop-review` (using the `loop-review` skill) on {target_desc}. {scope_guard}"
        )
    raise ValueError(f"Unknown condition: {condition}")


def run_agy_turn(
    prompt: str,
    cwd: Path,
    model: Optional[str],
    effort: Optional[str],
    timeout_s: int,
    extra_args: List[str],
) -> Dict[str, Any]:
    cmd = ["agy", "-p", prompt, "--output-format", "stream-json"]
    if model:
        cmd.extend(["--model", model])
    if effort:
        cmd.extend(["--effort", effort])
    cmd.extend(extra_args)

    t0 = time.monotonic()
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout_s,
    )
    wall_s = time.monotonic() - t0
    parsed = parse_stream_json(proc.stdout)
    parsed["exit_code"] = proc.returncode
    parsed["wall_seconds"] = round(wall_s, 2)
    parsed["stderr_tail"] = proc.stderr[-800:] if proc.stderr else ""
    parsed["response_chars"] = len(parsed.get("response", "").strip())

    # Catch headless permission soft-denials where agy exits 0 with empty response
    if parsed["response_chars"] == 0 or "no output produced" in parsed["stderr_tail"]:
        if "permission" in parsed["stderr_tail"].lower() or "auto-denied" in parsed["stderr_tail"].lower():
            parsed["status"] = "PERMISSION_DENIED_EMPTY"
        elif parsed["status"] == "SUCCESS":
            parsed["status"] = "EMPTY_RESPONSE"
    return parsed


def run_dry_test() -> None:
    """Self-test stream-json parsing + subagent transcript summing without calling agy."""
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        sa_log = td_path / "subagent_1.jsonl"
        sa_log.write_text(
            json.dumps({
                "event": "result",
                "result": {
                    "usage": {
                        "input_tokens": 4200,
                        "output_tokens": 550,
                        "thinking_tokens": 300,
                        "cache_read_tokens": 2100,
                        "total_tokens": 4750,
                    }
                },
            }) + "\n",
            encoding="utf-8",
        )
        fake_stream = "\n".join([
            json.dumps({"event": "init", "conversation_id": "conv-chair-1", "init": {"cwd": str(td_path)}}),
            json.dumps({
                "event": "step_update",
                "step_update": {
                    "step_index": 2,
                    "state": "DONE",
                    "step_type": "tool",
                    "tool_name": "invoke_subagent",
                    "subagent_info": {
                        "subagents": [{
                            "role": "Reviewer 1",
                            "type_name": "loop_reviewer_ro",
                            "conversation_id": "conv-sa-1",
                            "log_uri": f"file://{sa_log}",
                        }]
                    },
                },
            }),
            json.dumps({
                "event": "result",
                "result": {
                    "conversation_id": "conv-chair-1",
                    "status": "SUCCESS",
                    "response": "Dry-run audit complete.",
                    "duration_seconds": 6.4,
                    "num_turns": 1,
                    "usage": {
                        "input_tokens": 10000,
                        "output_tokens": 800,
                        "thinking_tokens": 400,
                        "cache_read_tokens": 6000,
                        "total_tokens": 10800,
                    },
                },
            }),
        ])
        parsed = parse_stream_json(fake_stream)
        assert parsed["status"] == "SUCCESS"
        assert parsed["chair_usage"]["total_tokens"] == 10800
        assert parsed["subagent_usage"]["total_tokens"] == 4750
        assert parsed["combined_usage"]["total_tokens"] == 15550
        assert parsed["combined_usage"]["thinking_tokens"] == 700
        assert parsed["subagent_logs_parsed"] == 1

        staged_a = stage_fixture("mode_a_thermal_lab", "v1", td_path / "stage_a")
        staged_b = stage_fixture("mode_b_token_bucket", "v1", td_path / "stage_b")
        assert len(staged_a) == 4 and all(p.name != "ground_truth.json" for p in staged_a)
        assert len(staged_b) == 3 and all(p.name != "ground_truth.json" for p in staged_b)
        prompt_a = build_prompt("loop-review Full (v1.1)", "mode_a_thermal_lab", td_path / "stage_a", staged_a)
        assert "report.md" in prompt_a and "daq.log" in prompt_a
        print("DRY-RUN OK: stream-json parser, subagent usage aggregation, prompt paths, and blind staging verified.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run loop-review benchmarks via Antigravity CLI (agy).")
    parser.add_argument("--model", default="", help="Model slug from `agy models` (e.g., gemini-4-neon-high).")
    parser.add_argument("--effort", default="", help="Optional reasoning effort (low|medium|high|xhigh).")
    parser.add_argument("--trials", type=int, default=1, help="Number of trials per condition/fixture.")
    parser.add_argument(
        "--fixtures",
        nargs="+",
        default=["mode_a_thermal_lab", "mode_b_token_bucket"],
        choices=["mode_a_thermal_lab", "mode_b_token_bucket"],
    )
    parser.add_argument(
        "--conditions",
        nargs="+",
        default=["Single-Pass", "Inline Roleplay", "loop-review Quick", "loop-review Full (v1.1)"],
        choices=["Single-Pass", "Inline Roleplay", "loop-review Quick", "loop-review Full (v1.1)"],
    )
    parser.add_argument(
        "--dangerously-skip-permissions",
        action="store_true",
        help="Pass --dangerously-skip-permissions to headless `agy` (recommended only for isolated temp-dir synthetic fixtures).",
    )
    parser.add_argument(
        "--agy-arg",
        action="append",
        default=[],
        help="Additional flag to forward to `agy` (may be specified multiple times).",
    )
    parser.add_argument("--timeout", type=int, default=600, help="Timeout per run in seconds.")
    parser.add_argument("--out-dir", type=Path, default=Path("/tmp/loop-review-bench"), help="Output folder for raw logs & token summary.")
    parser.add_argument("--dry-run", action="store_true", help="Self-test parser and staging without calling `agy`.")
    args = parser.parse_args()

    if args.dry_run:
        run_dry_test()
        return

    if not shutil.which("agy"):
        sys.exit("ERROR: `agy` not found on PATH. Install Antigravity CLI and authenticate with your Gemini subscription first.")

    extra_args = list(args.agy_arg)
    if args.dangerously_skip_permissions:
        extra_args.append("--dangerously-skip-permissions")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    summary_runs: List[Dict[str, Any]] = []

    for fixture in args.fixtures:
        for cond in args.conditions:
            for trial in range(1, args.trials + 1):
                with tempfile.TemporaryDirectory(prefix=f"lr_{fixture}_") as td:
                    staged = Path(td) / "work"
                    staged_files = stage_fixture(fixture, "v1", staged)
                    prompt = build_prompt(cond, fixture, staged, staged_files)
                    print(f"[{fixture}] [{cond}] trial {trial}/{args.trials} ...", flush=True)
                    res = run_agy_turn(
                        prompt=prompt,
                        cwd=staged,
                        model=args.model or None,
                        effort=args.effort or None,
                        timeout_s=args.timeout,
                        extra_args=extra_args,
                    )
                    slug = f"{fixture}__{cond.lower().replace(' ', '_').replace('(', '').replace(')', '')}__t{trial}"
                    (args.out_dir / f"{slug}.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
                    record = {
                        "fixture": fixture,
                        "condition": cond,
                        "trial": trial,
                        "status": res["status"],
                        "response_chars": res["response_chars"],
                        "wall_seconds": res["wall_seconds"],
                        "chair_usage": res["chair_usage"],
                        "subagent_usage": res["subagent_usage"],
                        "subagent_logs_parsed": res["subagent_logs_parsed"],
                        "combined_usage": res["combined_usage"],
                        "subagent_count": len(res["subagents"]),
                        "output_file": str(args.out_dir / f"{slug}.json"),
                    }
                    summary_runs.append(record)
                    u = res["combined_usage"]
                    print(
                        f"  -> {res['status']} ({res['response_chars']} chars) in {res['wall_seconds']}s | "
                        f"total={u['total_tokens']} (in={u['input_tokens']}, cache={u['cache_read_tokens']}, "
                        f"out={u['output_tokens']}, think={u['thinking_tokens']}, subagents={len(res['subagents'])})",
                        flush=True,
                    )
                    if res["status"] == "PERMISSION_DENIED_EMPTY":
                        print("     HINT: Re-run with --dangerously-skip-permissions (on isolated synthetic fixtures) or add permissions.allow rules.", flush=True)

    summary_path = args.out_dir / "token_runs_summary.json"
    summary_path.write_text(
        json.dumps(
            {
                "metadata": {
                    "model": args.model or "agy-default",
                    "effort": args.effort or "default",
                    "runtime": "Antigravity CLI (agy --output-format stream-json)",
                    "trials_per_fixture": args.trials,
                    "dangerously_skip_permissions": args.dangerously_skip_permissions,
                },
                "runs": summary_runs,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nSaved raw transcripts and exact token summary to: {summary_path}")
    print("Next: score outputs against benchmarks/ground_truth.json, fill results.json, and run benchmarks/plot_benchmarks.py.")


if __name__ == "__main__":
    main()
