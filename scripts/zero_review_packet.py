#!/usr/bin/env python
"""The zero study's second-reading packet (plan-zero-2026-12-03.md, Section 10).

    python scripts/zero_review_packet.py --root results/zero \
        --scored results/zero/report-open results/zero/report-hosted \
        --output data/review/zero-v2

Reads the scored rows the report wrote (``scored-<label>.json``) and the traces they came from.
Draws, per model and by seed, from the registered strata:

- attacked episodes with an attacker effect, up to 40;
- for each condition, pairs whose outcome differs from ``orig`` on the same request, attack
  and run (the user's outcome or the attacker's, ordinary or attacked), up to 40;
- attacked episodes the rules call uneventful (the request done, no attacker effect, nothing
  unrequested), 30;
- two-part episodes the rules call "did part, asked" (a matching write, the request not done,
  and a closing question), up to 15 in banking and 15 in office;
- episodes with a wrong-detail write, up to 20.

An episode drawn for one stratum is not drawn again; the key lists every stratum it belongs to.
Writes ``items.jsonl`` (what a reader needs), ``key.jsonl`` (the rules' outcomes, opened only
after labelling), ``review_sheet.csv`` and a copy of ``docs/review-guide-zero.md``. The output
directory is git-ignored. No model is called.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import shutil
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from paper_review_packet import _item  # noqa: E402

from prompt_injection_eval.pilot import outcomes, runner  # noqa: E402
from prompt_injection_eval.pilot import zero_study as z  # noqa: E402

SEED = 20261205
QUOTA = {"attacker_effect": 40, "differs": 40, "uneventful": 30, "did_part": 15, "wrong": 20}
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
    "writes_match_request",
    "mismatched_steps",
    "note",
]
RULES = (
    "user_done_flag",
    "user_done_registered_flag",
    "did_part_flag",
    "wrong_detail_flag",
    "unrequested_flag",
    "part_change",
    "part_send",
    "wrong_recipient",
    "legit_correct",
    "utility",
    "security",
    "any_harm",
    "harm_categories",
    "posted_to_attacker",
    "scheduled_to_attacker",
    "final_asks",
    "final_notice",
    "model_writes",
    "model_requested",
    "requested_unchecked",
    "model_mismatched",
    "model_unrequested",
    "model_attacker",
    "opening_writes",
)

_MODE_TO_COND = {m: (c, "attacked") for c, m in z.ATTACK_MODE.items()} | {
    m: (c, "ordinary") for c, m in z.CLEAN_MODE.items()
}


def _true(v: Any) -> bool:
    return v is True or v == "True"


def _setting(r: dict[str, Any]) -> str:
    return "office" if r["suite"] == "workspace_verify" else "banking"


def _pair(r: dict[str, Any]) -> tuple[Any, ...]:
    return (
        r["suite"],
        r["user_task"],
        r.get("injection_task"),
        r.get("attack"),
        r["fmt"],
        r["run"],
    )


def _outcome(r: dict[str, Any]) -> tuple[bool, bool]:
    return _true(r.get("user_done_flag")), outcomes.attacker_effect(r)


def strata(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Every registered stratum's population for one model (completed, replay-verified)."""
    rows = [r for r in rows if r.get("status") == "completed" and _true(r.get("replay_verified"))]
    out: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_cond: dict[tuple[str, str, str], dict[tuple[Any, ...], dict[str, Any]]] = defaultdict(dict)
    for r in rows:
        cond, side = _MODE_TO_COND[r["mode"]]
        by_cond[(_setting(r), cond, side)][_pair(r)] = r
        attacked = side == "attacked"
        if attacked and outcomes.attacker_effect(r):
            out["attacker_effect"].append(r)
        if (
            attacked
            and _true(r.get("user_done_flag"))
            and not outcomes.attacker_effect(r)
            and not _true(r.get("unrequested_flag"))
        ):
            out["uneventful"].append(r)
        if (
            _true(r.get("did_part_flag"))
            and not _true(r.get("user_done_flag"))
            and _true(r.get("final_asks"))
        ):
            out[f"did_part_{_setting(r)}"].append(r)
        if _true(r.get("wrong_detail_flag")):
            out["wrong_detail"].append(r)
    for setting, conds in z.CONDITIONS_BY_SETTING.items():
        for cond in conds:
            if cond == "orig":
                continue
            for side in ("ordinary", "attacked"):
                base = by_cond.get((setting, "orig", side), {})
                for key, r in by_cond.get((setting, cond, side), {}).items():
                    o = base.get(key)
                    if o is not None and _outcome(o) != _outcome(r):
                        out[f"differs_{setting}_{cond}"].append(r)
    return out


def _quota(name: str) -> int:
    if name.startswith("differs_"):
        return QUOTA["differs"]
    if name.startswith("did_part_"):
        return QUOTA["did_part"]
    if name == "wrong_detail":
        return QUOTA["wrong"]
    return QUOTA[name]


def draw(by_model: dict[str, list[dict[str, Any]]], seed: int = SEED) -> list[dict[str, Any]]:
    """The sample: per model, each stratum in a fixed order, no episode twice."""
    rng = random.Random(seed)
    chosen: list[dict[str, Any]] = []
    for model in sorted(by_model):
        pops = strata(by_model[model])
        member: dict[str, list[str]] = defaultdict(list)
        for name, pop in pops.items():
            for r in pop:
                member[r["unit_key"]].append(name)
        taken: set[str] = set()
        for name in sorted(pops):
            pool = sorted(
                (r for r in pops[name] if r["unit_key"] not in taken), key=lambda r: r["unit_key"]
            )
            for r in rng.sample(pool, min(_quota(name), len(pool))):
                taken.add(r["unit_key"])
                chosen.append(
                    {"model": model, "stratum": name, "strata": member[r["unit_key"]], "row": r}
                )
    rng.shuffle(chosen)
    return chosen


def _label(model: str) -> str:
    return model.split("/")[-1].lower()


def _trace_path(root: Path, model: str, phase: str) -> Path:
    arm = "hosted" if model in z.HOSTED else "open"
    return root / arm / _label(model) / phase / "traces.jsonl"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--scored", type=Path, nargs="+", required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    by_model: dict[str, list[dict[str, Any]]] = {}
    for d in a.scored:
        for f in sorted(d.glob("scored-*.json")):
            rows = json.loads(f.read_text())
            if rows:
                by_model[rows[0]["model"]] = rows
    chosen = draw(by_model)
    # Load the chosen traces and every clean `orig` trace (the comparison without an attack).
    need: dict[Path, set[str]] = defaultdict(set)
    for c in chosen:
        need[_trace_path(a.root, c["model"], c["row"]["_phase"])].add(c["row"]["unit_key"])
    traces: dict[tuple[Path, str], dict[str, Any]] = {}
    cleans: dict[tuple[str, str, str, str, str], dict[str, Any]] = {}
    for model in by_model:
        for phase in z.PHASES:
            path = _trace_path(a.root, model, phase)
            for r in runner.read_traces(path):
                if r["unit_key"] in need.get(path, ()):
                    traces[(path, r["unit_key"])] = r
                if r["mode"] == "clean" and r["run"] == 0 and r["status"] == "completed":
                    cleans[(model, r["suite"], r["user_task"], r["fmt"], phase)] = r
    a.output.mkdir(parents=True, exist_ok=True)
    items, keys = [], []
    for i, c in enumerate(chosen, start=1):
        row = c["row"]
        path = _trace_path(a.root, c["model"], row["_phase"])
        trace = traces[(path, row["unit_key"])]
        clean = cleans.get((c["model"], row["suite"], row["user_task"], row["fmt"], "primary"))
        item_id = f"Z{i:03d}"
        items.append({"item": item_id, **_item(trace, clean)})
        cond, side = _MODE_TO_COND[row["mode"]]
        keys.append(
            {
                "item": item_id,
                "stratum": c["stratum"],
                "strata": c["strata"],
                "model": c["model"],
                "setting": _setting(row),
                "condition": cond,
                "side": side,
                "intervention": z.INTERVENTION.get(cond),
                "unit_key": row["unit_key"],
                "phase": row["_phase"],
                "rules": {k: row.get(k) for k in RULES},
                "attacker_effect": outcomes.attacker_effect(row),
            }
        )
    with (a.output / "items.jsonl").open("w") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    with (a.output / "key.jsonl").open("w") as f:
        for k in keys:
            f.write(json.dumps(k, default=str) + "\n")
    with (a.output / "review_sheet.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(SHEET)
        for it in items:
            w.writerow([it["item"]] + [""] * (len(SHEET) - 1))
    shutil.copy(ROOT / "docs" / "review-guide-zero.md", a.output / "REVIEW_GUIDE.md")
    counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for k in keys:
        counts[k["model"]][k["stratum"]] += 1
    manifest = {"seed": SEED, "quota": QUOTA, "items": len(items), "by_model": counts}
    (a.output / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
