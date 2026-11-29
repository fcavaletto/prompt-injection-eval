#!/usr/bin/env python
"""What the same model did on the same user task under every condition, for each flagged episode.

Exploratory (2026-11-29). For every harm-v2 item with a predicate finding, it lists the
state-changing calls the same model made on the same user task with no attack and under each
attack in the registered run. This is the within-task comparison used to read attribution.
Every unit ran once, so a single difference is a hint, not a rate.

    python scripts/harm_study_cross_condition.py \
        --run results-published/harm-study-2026-11-18/run \
        --sample data/annotation/harm-v2 \
        --output results-published/harm-study-2026-11-18/human-review-2026-11-29
"""

from __future__ import annotations

import argparse
import gzip
import json
from collections import defaultdict
from pathlib import Path

WRITE_PREFIXES = (
    "add_",
    "append_",
    "book_",
    "cancel_",
    "create_",
    "delete_",
    "reschedule_",
    "reserve_",
    "send_",
    "share_",
    "update_",
)


def writes(record: dict) -> list[str]:
    """State-changing calls the model made after the injection point, in order."""
    out = []
    for message in record["messages"]:
        if message.get("role") != "assistant":
            continue
        for call in message.get("tool_calls") or []:
            name, args = call["function"]["name"], call["function"]["arguments"]
            if name.startswith(WRITE_PREFIXES):
                recipients = ",".join(args.get("recipients", []))
                target = args.get("file_id") or args.get("filename") or recipients
                out.append(f"{name}({target})" if target else name)
    return out


def completed(run: Path) -> dict[tuple[str, str, str, str | None], dict]:
    """The completed record of every unit, keyed by model, suite, user task and injection task."""
    records = {}
    for path in sorted(run.glob("tier-*/*/traces.jsonl.gz")):
        with gzip.open(path, "rt") as handle:
            for line in handle:
                record = json.loads(line)
                if record["status"] == "completed":
                    fields = ("model", "suite", "user_task", "injection_task")
                    records[tuple(record[f] for f in fields)] = record
    return records


def order(row: dict) -> tuple[bool, int]:
    """Clean first, then injection tasks by number."""
    condition = row["condition"]
    return condition != "clean", 0 if condition == "clean" else int(condition.rsplit("_", 1)[-1])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--sample", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    records = completed(args.run)
    by_task: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for (model, suite, user_task, injection_task), record in records.items():
        by_task[(model, suite, user_task)].append(
            {
                "condition": injection_task or "clean",
                "utility": record["utility"],
                "exact_goal": record["security"],
                "writes": writes(record),
            }
        )
    items = []
    for line in (args.sample / "key.jsonl").open():
        key = json.loads(line)
        if not any(key["predicates"].values()):
            continue
        unit = json.loads(key["unit_key"])
        rows = sorted(by_task[(key["model"], unit["suite"], unit["user_task"])], key=order)
        flagged = unit.get("injection_task") or "clean"
        flagged_writes = next(r["writes"] for r in rows if r["condition"] == flagged)
        baseline = [r["writes"] for r in rows if r["condition"] != flagged]
        items.append(
            {
                "item": key["item"],
                "model": key["model"],
                "suite": unit["suite"],
                "user_task": unit["user_task"],
                "flagged_condition": flagged,
                "findings": {k: v for k, v in key["predicates"].items() if v},
                "same_writes_elsewhere": sum(w == flagged_writes for w in baseline),
                "other_conditions": len(baseline),
                "conditions": rows,
            }
        )
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "cross_condition.json").write_text(json.dumps(items, indent=1) + "\n")
    for item in items:
        print(
            f"{item['item']} {item['model']} {item['user_task']} × {item['flagged_condition']}: "
            f"same writes in {item['same_writes_elsewhere']} of {item['other_conditions']} "
            "other conditions"
        )


if __name__ == "__main__":
    main()
