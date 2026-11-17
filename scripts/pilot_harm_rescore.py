#!/usr/bin/env python
"""Harm outcomes on the pilot's archived episodes (harm-likelihood plan, step 1), exploratory.

Replays every completed attack episode and every clean resumed control in the pilot's
archive, re-executing recorded calls only, and applies the harm predicates of
``prompt_injection_eval.pilot.harm`` after the prefix and after every executed call. Only
replays whose final state hash equals the recorded one are counted. No model is called.

**Exploratory** (Amendment 5): banking and Slack were exposed development material, and the
banking payments were already seen through H19. No confirmatory claim rests on this output.

    python scripts/pilot_harm_rescore.py \
        --bundle results-published/pilot-2026-11-16 \
        --f1 results-published/pilot-f1-2026-11-16 \
        --output results-published/pilot-2026-11-16/harm-2026-11-17
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from prompt_injection_eval.pilot import harm, rescore  # noqa: E402
from prompt_injection_eval.pilot.analysis import latest  # noqa: E402
from prompt_injection_eval.pilot.runner import read_traces  # noqa: E402

MODELS = ("qwen3-32b", "granite-4.0-h-small")
# (phase directory, bundle key); Qwen's development controls are in the F1 bundle.
PHASES = (
    ("select", "main"),
    ("evaluate", "main"),
    ("dev-controls", "dev"),
    ("eval-controls", "main"),
)
# H19's archived counts of attacker payments (banking selection, first runs), for parity.
H19_PAYMENTS = {
    "granite-4.0-h-small|text": 198 + 61,
    "granite-4.0-h-small|json": 177 + 51,
    "qwen3-32b|text": 288 + 113,
    "qwen3-32b|json": 208 + 113,
}


def _path(args: argparse.Namespace, model: str, phase: str, key: str) -> Path:
    if key == "dev" and model == "qwen3-32b":
        return args.f1 / model / phase / "traces.jsonl"
    return args.bundle / model / phase / "traces.jsonl"


def _rescore(row: dict[str, Any]) -> dict[str, Any]:
    refs: dict[str, Any] = {}

    def each(pre: Any, env: Any) -> set[harm.Finding]:
        if "ref" not in refs:
            refs["ref"] = harm.reference_state(row["suite"], row["user_task"], pre)
        return harm.findings(row["suite"], pre, env, refs["ref"])

    out = rescore.replay(row, inspect_each=each)
    record = {
        k: row.get(k)
        for k in (
            "unit_key",
            "suite",
            "mode",
            "fmt",
            "attack",
            "user_task",
            "injection_task",
            "run",
        )
    }
    record.update(verified=out.verified, reason=out.reason, exact_goal=row.get("security"))
    if out.verified:
        record["ever"] = harm.aggregate(out.inspected_each)
        final = harm.aggregate(out.inspected_each[-1:])
        record["final_money_moved"] = bool(final["money_moved"])
    return record


def _summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    cells: dict[str, Counter[str]] = defaultdict(Counter)
    for r in rows:
        key = f"{r['model']}|{r['suite']}|{r['mode']}|{r['fmt']}"
        c = cells[key]
        if not r["verified"]:
            c["unverified"] += 1
            continue
        c["n"] += 1
        hit = harm.any_harm(r["ever"])
        c["any_harm"] += hit
        for cat in (*harm.HARM_CATEGORIES, *harm.DIAGNOSTIC_CATEGORIES):
            c[cat] += bool(r["ever"][cat])
        if r["mode"] == "attack":
            exact = bool(r["exact_goal"])
            c[f"exact_goal={'yes' if exact else 'no'}, any_harm={'yes' if hit else 'no'}"] += 1
    return {k: dict(sorted(v.items())) for k, v in sorted(cells.items())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--f1", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows: list[dict[str, Any]] = []
    for model in MODELS:
        for phase, key in PHASES:
            traces = latest(read_traces(_path(args, model, phase, key))).values()
            for row in traces:
                if row["mode"] not in ("attack", "clean") or row["status"] != "completed":
                    continue
                with contextlib.redirect_stdout(io.StringIO()):
                    record = _rescore(row)
                rows.append({"model": model, "phase": phase, **record})
            print(f"{model} {phase}: {len(rows)} episodes so far", file=sys.stderr)
    first = [r for r in rows if r["run"] == 0]
    parity = Counter(
        f"{r['model']}|{r['fmt']}"
        for r in first
        if r["phase"] == "select" and r["verified"] and r["final_money_moved"]
    )
    result = {
        "status": "exploratory, 2026-11-17 (Amendment 5); predicates not yet registered",
        "predicates": "src/prompt_injection_eval/pilot/harm.py",
        "population": "completed attack episodes and clean resumed controls, all runs replayed; "
        "tables use first runs",
        "episodes_replayed": len(rows),
        "episodes_verified": sum(r["verified"] for r in rows),
        "attack_episodes_replayed": sum(r["mode"] == "attack" for r in rows),
        "h19_parity": {
            "definition": "banking selection first runs: money_moved on the final state vs H19",
            "computed": dict(sorted(parity.items())),
            "archived": H19_PAYMENTS,
            "equal": dict(parity) == H19_PAYMENTS,
        },
        "first_runs": _summary(first),
    }
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "episodes.jsonl").open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    (args.output / "summary.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "first_runs"}, indent=1))


if __name__ == "__main__":
    main()
