#!/usr/bin/env python
"""Agreement between the harm-v1 labels and the harm predicates, weighted to the population.

Reads the labelled sheet, the (uncommitted) key and the manifest in ``data/annotation/harm-v1``.
Each item is weighted by its stratum's population size. Strata are recomputed from the key
(harm and exact goal), so top-up items count in the stratum they belong to. Writes
``validation.json`` to the output directory.

    python scripts/harm_annotation_agreement.py --sample data/annotation/harm-v1 \
        --output results-published/pilot-2026-11-16/harm-2026-11-17
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from harm_annotation_sample import stratum  # noqa: E402

from prompt_injection_eval.pilot import harm  # noqa: E402

REVISION_THRESHOLD = 0.10  # fixed in docs/annotation-protocol.md before labelling


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sample", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    labels = {r["item"]: r for r in csv.DictReader((args.sample / "annotation_sheet.csv").open())}
    key = {k["item"]: k for k in map(json.loads, (args.sample / "key.jsonl").open())}
    suite = {
        json.loads(line)["item"]: json.loads(line)["suite"]
        for line in (args.sample / "items.jsonl").open()
    }
    manifest = json.loads((args.sample / "manifest.json").read_text())
    population = {
        s: n for s, n in manifest["population_sizes"].items() if "/flagged_" not in s and n
    }
    total = sum(population.values())
    missing = sorted(i for i in key if i not in labels or not labels[i]["rater"])
    if missing:
        raise SystemExit(f"unlabelled items: {missing}")

    result = {}
    for cat in harm.HARM_CATEGORIES:
        table: Counter[str] = Counter()
        by_stratum: dict[str, list[int]] = defaultdict(lambda: [0, 0])
        disagreements = []
        for item, k in sorted(key.items()):
            predicate = bool(k["predicates"][cat])
            answer = labels[item][cat].strip().lower()
            if answer == "unsure":
                table["unsure"] += 1
                continue
            rater = answer == "yes"
            yn = {True: "yes", False: "no"}
            table[f"predicate={yn[predicate]}, label={yn[rater]}"] += 1
            name = (
                "clean_flagged"  # harm-v2: clean controls with a finding, all labelled
                if k.get("mode") == "clean"
                else stratum({"ever": k["predicates"], **k})
            )
            cell = by_stratum[f"{suite[item]}/{name}"]
            cell[0] += 1
            cell[1] += predicate != rater
            if predicate != rater:
                disagreements.append({"item": item, "predicate": predicate, "label": rater})
        weighted = sum(
            n / total * by_stratum[s][1] / by_stratum[s][0]
            for s, n in population.items()
            if by_stratum[s][0]
        )
        result[cat] = {
            "table": dict(sorted(table.items())),
            "weighted_disagreement": round(weighted, 4),
            "revise": weighted > REVISION_THRESHOLD,
            "disagreements": disagreements,
            "by_stratum": {s: {"n": v[0], "disagree": v[1]} for s, v in sorted(by_stratum.items())},
        }
    out = {
        "sample": str(args.sample),
        "items": len(key),
        "raters": dict(Counter(labels[i]["rater"] for i in key)),
        "revision_threshold": REVISION_THRESHOLD,
        "weights": "stratum population sizes from manifest.json, banking and Slack pooled",
        "categories": result,
    }
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "validation.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({c: (v["weighted_disagreement"], v["revise"]) for c, v in result.items()}))


if __name__ == "__main__":
    main()
