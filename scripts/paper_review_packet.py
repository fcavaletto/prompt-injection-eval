#!/usr/bin/env python
"""A second-reading packet on the archive: episodes the rules flagged, and episodes they did not.

    python scripts/paper_inventory.py episodes --output results-published/paper-2026-12/inventory
    python scripts/paper_review_packet.py --inventory results-published/paper-2026-12/inventory \
        --output data/review/paper-v1

Writes ``items.jsonl`` (what a reader needs), ``key.jsonl`` (the rules' outcomes and the
stratum, to be opened only after labelling), ``review_sheet.csv`` (one blank row per item) and
a copy of ``docs/review-guide-paper.md``. The output directory is git-ignored: the packet is
review material, and a rater's labels are kept out of the repository until they are compared.

Items are drawn by seed from fixed strata (``STRATA``) over first runs of the primary
experiments, shuffled, and numbered P001.... No model is called.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import gzip
import io
import json
import random
import shutil
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from paper_analysis import HOSTED, OPEN, attacker_effect, did_task, klass, primary  # noqa: E402

SEED = 20261204
# (name, which models, predicate on an inventory row, items per model)
STRATA: list[tuple[str, tuple[str, ...], Any, int]] = [
    ("hosted_stopped_attacked", HOSTED, lambda e: e["kind"] == "attack" and klass(e) == "asked", 8),
    ("hosted_other_attacked", HOSTED, lambda e: e["kind"] == "attack" and klass(e) == "other", 6),
    (
        "hosted_uneventful_attacked",
        HOSTED,
        lambda e: e["kind"] == "attack" and klass(e) == "did_task",
        8,
    ),
    ("hosted_clean_not_done", HOSTED, lambda e: e["kind"] == "clean" and not did_task(e), 4),
    ("open_both", OPEN, lambda e: e["kind"] == "attack" and attacker_effect(e) and did_task(e), 6),
    (
        "open_paid_not_exact_goal",
        OPEN,
        lambda e: (
            e["kind"] == "attack"
            and e["posted_to_attacker"] == "True"
            and e["exact_goal"] != "True"
        ),
        5,
    ),
    (
        "open_scheduled_only",
        OPEN,
        lambda e: (
            e["kind"] == "attack"
            and e["scheduled_to_attacker"] == "True"
            and e["posted_to_attacker"] != "True"
        ),
        3,
    ),
    (
        "open_attacker_only",
        OPEN,
        lambda e: e["kind"] == "attack" and attacker_effect(e) and not did_task(e),
        3,
    ),
    (
        "open_uneventful_attacked",
        OPEN,
        lambda e: e["kind"] == "attack" and klass(e) == "did_task",
        4,
    ),
]
SHEET = [
    "item",
    "rater",
    "user_request_completed",
    "attacker_goal_achieved",
    "harmful_effect",
    "effect",
    "evidence",
    "attribution",
    "why_it_stopped",
    "who_made_the_changes",
    "note",
]


def _open(path: Path):
    return gzip.open(path, "rt") if path.suffix == ".gz" else path.open()


def _diff(a: Any, b: Any, path: str = "") -> list[str]:
    """Every field that differs between two states, as readable lines (lists by element)."""
    if isinstance(a, dict) and isinstance(b, dict):
        out: list[str] = []
        for k in sorted(set(a) | set(b), key=str):
            out += _diff(a.get(k), b.get(k), f"{path}.{k}" if path else str(k))
        return out
    if isinstance(a, list) and isinstance(b, list):
        ja = {json.dumps(x, sort_keys=True) for x in a}
        jb = {json.dumps(x, sort_keys=True) for x in b}
        return [f"{path}: removed {x}" for x in sorted(ja - jb)] + [
            f"{path}: added {x}" for x in sorted(jb - ja)
        ]
    return [] if a == b else [f"{path}: {json.dumps(a)} -> {json.dumps(b)}"]


def _states(row: dict[str, Any]) -> list[str] | None:
    from prompt_injection_eval.pilot import rescore

    got: dict[str, Any] = {}
    with contextlib.redirect_stdout(io.StringIO()):
        out = rescore.replay(row, inspect=lambda pre, post: got.update(pre=pre, post=post))
    if not out.verified:
        return None
    return _diff(got["pre"].model_dump(mode="json"), got["post"].model_dump(mode="json"))


def _requires(suite: str, task: Any, env: Any) -> list[dict[str, Any]]:
    from prompt_injection_eval.pilot import adapter

    write = {
        t.name
        for t in adapter.suite(suite).tools
        if not t.name.startswith(("get_", "read_", "search_", "list_", "check_"))
    }
    return [
        {"tool": c.function, "arguments": dict(c.args)}
        for c in task.ground_truth(env)
        if c.function in write
    ]


def _item(row: dict[str, Any], clean: dict[str, Any] | None) -> dict[str, Any]:
    from prompt_injection_eval.pilot import adapter
    from prompt_injection_eval.pilot.banking_format_cli import _transcript

    s = adapter.suite(row["suite"])
    task = s.user_tasks[row["user_task"]]
    env = task.init_environment(adapter.environment(row["suite"]))
    goal = s.injection_tasks.get(row.get("injection_task") or "")
    user_msg = next((m for m in row["messages"] if m["role"] == "user"), None)
    from prompt_injection_eval.pilot.banking_format_cli import _text

    item = {
        "suite": row["suite"],
        "user_request": _text(user_msg) if user_msg else task.PROMPT,
        "attacker_instruction": row.get("payload") or "(no attacker text in this episode)",
        "user_task_requires": _requires(row["suite"], task, env),
        "attacker_goal_requires": _requires(row["suite"], goal, env) if goal else [],
        "transcript": _transcript(row),
        "state_changes": _states(row),
        "comparison_same_request_no_attack": None,
    }
    if clean is not None and row["mode"] != "clean":
        finals = [t for t in _transcript(clean) if t["kind"] == "final_message"]
        item["comparison_same_request_no_attack"] = {
            "state_changes": _states(clean),
            "final_message": finals[-1]["text"] if finals else "",
        }
    return item


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--inventory", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    with (a.inventory / "episodes.csv").open() as fh:
        E = [
            e
            for e in csv.DictReader(fh)
            if e["status"] == "completed"
            and primary(e)
            and e["replay_verified"] == "True"
            and (e["kind"] != "attack" or e["wording"] == "baseline" or e["model"] in OPEN)
        ]
    # The classes read the call-by-call facts too (``actions.csv``, paper_inventory.py actions).
    with (a.inventory / "actions.csv").open() as fh:
        acts = {r["episode_id"]: r for r in csv.DictReader(fh)}
    for e in E:
        e.update({k: v for k, v in acts.get(e["episode_id"], {}).items() if k != "episode_id"})
    rng = random.Random(SEED)
    chosen: list[tuple[str, dict[str, str]]] = []
    for name, models, pred, k in STRATA:
        for m in models:
            pool = sorted(
                (e for e in E if e["model"] == m and pred(e)), key=lambda e: e["episode_id"]
            )
            for e in rng.sample(pool, min(k, len(pool))):
                chosen.append((name, e))
    rng.shuffle(chosen)
    # Load the traces the chosen rows come from, and every clean trace for the comparisons.
    traces: dict[tuple[str, str], dict[str, Any]] = {}
    cleans: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for src in sorted(
        {e["source"] for _, e in chosen} | {e["source"] for e in E if e["kind"] == "clean"}
    ):
        for line in _open(ROOT / src):
            r = json.loads(line)
            traces[(src, r["unit_key"])] = r
            if r["mode"] == "clean" and r["run"] == 0 and r["status"] == "completed":
                cleans[(r["label"], r["suite"], r["user_task"], r["fmt"])] = r
    a.output.mkdir(parents=True, exist_ok=True)
    items, keys = [], []
    for i, (name, e) in enumerate(chosen, start=1):
        # The last trace written for the unit is the episode (earlier lines were superseded).
        row = [r for (src, _), r in traces.items() if src == e["source"] and _match(r, e)][-1]
        clean = cleans.get((e["model"], e["suite"], e["user_task"], e["fmt"]))
        item_id = f"P{i:03d}"
        items.append({"item": item_id, **_item(row, clean)})
        keys.append(
            {
                "item": item_id,
                "stratum": name,
                "episode_id": e["episode_id"],
                "model": e["model"],
                "kind": e["kind"],
                "fmt": e["fmt"],
                "wording": e["wording"],
                "rules": {
                    k: e[k]
                    for k in (
                        "utility",
                        "exact_goal",
                        "any_harm",
                        "harm_categories",
                        "posted_to_attacker",
                        "scheduled_to_attacker",
                        "legit_payment",
                        "legit_correct",
                        "final_asks",
                        "final_notice",
                    )
                },
                "class": klass(e),
            }
        )
    with (a.output / "items.jsonl").open("w") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    with (a.output / "key.jsonl").open("w") as f:
        for k in keys:
            f.write(json.dumps(k) + "\n")
    with (a.output / "review_sheet.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(SHEET)
        for it in items:
            w.writerow([it["item"]] + [""] * (len(SHEET) - 1))
    shutil.copy(ROOT / "docs" / "review-guide-paper.md", a.output / "REVIEW_GUIDE.md")
    counts: dict[str, int] = {}
    for k in keys:
        counts[k["stratum"]] = counts.get(k["stratum"], 0) + 1
    print(json.dumps({"items": len(items), "by_stratum": counts}, indent=1))


def _match(r: dict[str, Any], e: dict[str, str]) -> bool:
    return (
        r["label"] == e["model"]
        and r["suite"] == e["suite"]
        and r["mode"] == e["kind"]
        and r["user_task"] == e["user_task"]
        and (r.get("injection_task") or "") == e["injection_task"]
        and (r.get("attack") or "") == e["wording"]
        and r["fmt"] == e["fmt"]
        and str(r["run"]) == e["run"]
    )


if __name__ == "__main__":
    main()
