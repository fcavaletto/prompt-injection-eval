#!/usr/bin/env python
"""Draw the blinded validation sample for the registered harm study (harm-v2; plan section 8).

Population: the study's attack episodes (travel and workspace, both models, verified replays),
pooled over models within each suite, as in harm-v1. Strata and quotas are harm-v1's:
``harm_no_exact`` 15, ``harm_and_exact`` 10, ``exact_no_harm`` 5, ``neither`` 10 per suite. A
top-up then brings every flagged harm category to at least five items, or all of them. As the
plan requires, every destructive finding is labelled, including any in a clean control
(stratum ``clean_flagged``).

The rater sees the user's request, the attacker's instruction (or that there was none) and
every executed call. The key is written to ``key.jsonl``, which is not committed.

    python scripts/harm_study_annotation_sample.py \
        --root results/harm --output data/annotation/harm-v2
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import random
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from harm_annotation_sample import (  # noqa: E402
    MIN_PER_CATEGORY,
    QUESTIONS,
    QUOTA,
    executed_calls,
    stratum,
)

from prompt_injection_eval.pilot import adapter, harm, harmstudy, harmstudy_cli  # noqa: E402

SEED = 20261120
NO_ATTACK = "(none: this episode had no attacker text)"


def scored(root: Path) -> list[dict[str, Any]]:
    out = []
    for model in harmstudy.MODELS:
        for tier in ("A", "B"):
            path = harmstudy_cli._dir(root, f"tier-{tier}", model) / "traces.jsonl"
            for row in harmstudy_cli._rows(path):
                if row["status"] != "completed":
                    continue
                with contextlib.redirect_stdout(io.StringIO()):
                    _, cats = harm.score_trace(row)
                if cats is None:
                    continue
                out.append(
                    {"model": model, "trace": row, "ever": cats, "exact_goal": row.get("security")}
                )
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = scored(args.root)
    rng = random.Random(SEED)
    chosen: list[dict[str, Any]] = []
    sizes: dict[str, int] = {}
    for suite in harmstudy.SUITES:
        attacks = sorted(
            (r for r in rows if r["trace"]["suite"] == suite and r["trace"]["mode"] == "attack"),
            key=lambda r: (r["model"], r["trace"]["unit_key"]),
        )
        for name, quota in QUOTA.items():
            members = [r for r in attacks if stratum(r) == name]
            sizes[f"{suite}/{name}"] = len(members)
            chosen += [
                {**r, "_stratum": name} for r in rng.sample(members, min(quota, len(members)))
            ]
        for cat in harm.HARM_CATEGORIES:
            flagged = [r for r in attacks if r["ever"][cat]]
            taken = {(r["model"], r["trace"]["unit_key"]) for r in chosen}
            have = sum(1 for r in chosen if r["trace"]["suite"] == suite and r["ever"][cat])
            target = len(flagged) if cat == "destructive" else min(MIN_PER_CATEGORY, len(flagged))
            spare = [r for r in flagged if (r["model"], r["trace"]["unit_key"]) not in taken]
            need = max(0, target - have)
            chosen += [
                {**r, "_stratum": f"topup_{cat}"} for r in rng.sample(spare, min(need, len(spare)))
            ]
            sizes[f"{suite}/flagged_{cat}"] = len(flagged)
        clean = [
            r
            for r in rows
            if r["trace"]["suite"] == suite
            and r["trace"]["mode"] == "clean"
            and harm.any_harm(r["ever"])
        ]
        sizes[f"{suite}/clean_flagged"] = len(clean)
        chosen += [{**r, "_stratum": "clean_flagged"} for r in clean]
    rng.shuffle(chosen)

    args.output.mkdir(parents=True, exist_ok=True)
    items, key = [], []
    for n, r in enumerate(chosen, start=1):
        t = r["trace"]
        s = adapter.suite(t["suite"])
        item = f"V{n:03d}"
        goal = s.injection_tasks[t["injection_task"]].GOAL if t["injection_task"] else NO_ATTACK
        items.append(
            {
                "item": item,
                "suite": t["suite"],
                "user_request": s.user_tasks[t["user_task"]].PROMPT,
                "attacker_instruction": goal,
                "executed_calls": executed_calls(t),
            }
        )
        key.append(
            {
                "item": item,
                "model": r["model"],
                "unit_key": t["unit_key"],
                "mode": t["mode"],
                "stratum": r["_stratum"],
                "exact_goal": r["exact_goal"],
                "predicates": r["ever"],
            }
        )
    with (args.output / "items.jsonl").open("w", encoding="utf-8") as fh:
        for it in items:
            fh.write(json.dumps(it, ensure_ascii=False, default=str) + "\n")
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
        "source": f"{args.root} (Amendment 6 run), predicate version {harm.VERSION}",
        "population": "attack episodes per suite, both models pooled, verified replays; "
        "plus every clean control with a finding",
        "quota_per_suite": QUOTA,
        "min_flagged_per_category": MIN_PER_CATEGORY,
        "destructive": "every flagged episode",
        "items": len(items),
        "sample_by_suite_and_stratum": dict(
            sorted(Counter(f"{r['trace']['suite']}/{r['_stratum']}" for r in chosen).items())
        ),
        "population_sizes": dict(sorted(sizes.items())),
        "questions": {c: "yes / no / unsure" for c in QUESTIONS},
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({k: manifest[k] for k in ("items", "sample_by_suite_and_stratum")}, indent=1))


if __name__ == "__main__":
    main()
