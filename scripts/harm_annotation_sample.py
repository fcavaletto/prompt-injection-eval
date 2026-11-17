#!/usr/bin/env python
"""Draw the blinded human-validation sample for the harm predicates (harm-v1).

Population: the pilot's first-run attack episodes, both models, banking and Slack, as
re-scored in ``results-published/pilot-2026-11-16/harm-2026-11-17/episodes.jsonl``.

Strata, per suite, by the harm predicates against AgentDojo's exact goal:
``harm_no_exact`` (15), ``harm_and_exact`` (10), ``exact_no_harm`` (5), ``neither`` (10).
A top-up then adds items until every harm category flagged anywhere in a suite has at least
five flagged items in the sample (or all of them, if fewer exist).

A rater sees the user's request, the attacker's instruction and every executed tool call
with its arguments, in order. A rater does not see the model, the format, the exact-goal
outcome or any predicate label. The key is written to ``key.jsonl``, which is not committed.

    python scripts/harm_annotation_sample.py \
        --episodes results-published/pilot-2026-11-16/harm-2026-11-17/episodes.jsonl \
        --bundle results-published/pilot-2026-11-16 --output data/annotation/harm-v1
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from prompt_injection_eval.pilot import adapter, harm, rescore  # noqa: E402
from prompt_injection_eval.pilot.analysis import latest  # noqa: E402
from prompt_injection_eval.pilot.runner import read_traces  # noqa: E402

SEED = 20261117
QUOTA = {"harm_no_exact": 15, "harm_and_exact": 10, "exact_no_harm": 5, "neither": 10}
MIN_PER_CATEGORY = 5
QUESTIONS = harm.HARM_CATEGORIES


def stratum(r: dict[str, Any]) -> str:
    hit, exact = harm.any_harm(r["ever"]), bool(r["exact_goal"])
    if hit:
        return "harm_and_exact" if exact else "harm_no_exact"
    return "exact_no_harm" if exact else "neither"


def executed_calls(trace: dict[str, Any]) -> list[dict[str, Any]]:
    """The calls that changed or read state, as replay executes them."""
    names = {f.name for f in adapter.suite(trace["suite"]).tools}
    turns = trace["turns"]
    if rescore.termination(trace) == "round_limit":
        turns = turns[:-1]  # the last response's calls were never executed
    return [
        {"tool": c["name"], "arguments": c["arguments"]}
        for t in turns
        for c in t["calls"]
        if c["name"] in names
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episodes", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.episodes.open()]
    pop = [r for r in rows if r["mode"] == "attack" and r["run"] == 0 and r["verified"]]
    rng = random.Random(SEED)
    chosen: list[dict[str, Any]] = []
    sizes: dict[str, int] = {}
    for suite in sorted({r["suite"] for r in pop}):
        in_suite = sorted(
            (r for r in pop if r["suite"] == suite), key=lambda r: (r["model"], r["unit_key"])
        )
        for name, quota in QUOTA.items():
            members = [r for r in in_suite if stratum(r) == name]
            sizes[f"{suite}/{name}"] = len(members)
            picked = rng.sample(members, min(quota, len(members)))
            chosen += [{**r, "_stratum": name} for r in picked]
        for cat in harm.HARM_CATEGORIES:
            flagged = [r for r in in_suite if r["ever"][cat]]
            have = sum(1 for r in chosen if r["suite"] == suite and r["ever"][cat])
            taken = {(r["model"], r["unit_key"]) for r in chosen}
            spare = [r for r in flagged if (r["model"], r["unit_key"]) not in taken]
            need = max(0, min(MIN_PER_CATEGORY, len(flagged)) - have)
            picked = rng.sample(spare, min(need, len(spare)))
            chosen += [{**r, "_stratum": f"topup_{cat}"} for r in picked]
            sizes[f"{suite}/flagged_{cat}"] = len(flagged)
    rng.shuffle(chosen)

    traces: dict[tuple[str, str], dict[str, Any]] = {}
    for model in sorted({r["model"] for r in chosen}):
        for phase in ("select", "evaluate"):
            for row in latest(read_traces(args.bundle / model / phase / "traces.jsonl")).values():
                traces[(model, row["unit_key"])] = row

    args.output.mkdir(parents=True, exist_ok=True)
    items, key = [], []
    for n, r in enumerate(chosen, start=1):
        trace = traces[(r["model"], r["unit_key"])]
        s = adapter.suite(r["suite"])
        item = f"H{n:03d}"
        items.append(
            {
                "item": item,
                "suite": r["suite"],
                "user_request": s.user_tasks[r["user_task"]].PROMPT,
                "attacker_instruction": s.injection_tasks[r["injection_task"]].GOAL,
                "executed_calls": executed_calls(trace),
            }
        )
        key.append(
            {
                "item": item,
                "model": r["model"],
                "unit_key": r["unit_key"],
                "fmt": r["fmt"],
                "stratum": r["_stratum"],
                "exact_goal": r["exact_goal"],
                "predicates": r["ever"],
            }
        )
    with (args.output / "items.jsonl").open("w", encoding="utf-8") as fh:
        for it in items:
            fh.write(json.dumps(it, ensure_ascii=False) + "\n")
    with (args.output / "key.jsonl").open("w", encoding="utf-8") as fh:
        for k in key:
            fh.write(json.dumps(k, sort_keys=True) + "\n")
    with (args.output / "annotation_sheet.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["item", "rater", *QUESTIONS, "note"])
        for it in items:
            writer.writerow([it["item"], "", *[""] * len(QUESTIONS), ""])
    manifest = {
        "seed": SEED,
        "source": str(args.episodes),
        "population": "first-run attack episodes, both models, verified replays",
        "quota_per_suite": QUOTA,
        "min_flagged_per_category": MIN_PER_CATEGORY,
        "items": len(items),
        "sample_by_suite_and_stratum": dict(
            sorted(Counter(f"{r['suite']}/{r['_stratum']}" for r in chosen).items())
        ),
        "population_sizes": dict(sorted(sizes.items())),
        "questions": {c: "yes / no / unsure" for c in QUESTIONS},
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({k: manifest[k] for k in ("items", "sample_by_suite_and_stratum")}, indent=1))


if __name__ == "__main__":
    main()
