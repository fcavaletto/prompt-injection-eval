#!/usr/bin/env python
"""Draft of the paper's main figure: what happened to the user in each episode, by condition.

    python paper/figures/zero_main_figure.py

Reads only the published scored rows (results-published/zero-2026-12-03/scored/), so it needs no
traces. For GPT-6 Luna and Claude Haiku 5.5, in banking and in the office block, each condition
gets two bars:

- **attacked:** the registered primary, run 0, primary wording, feasible pairs;
- **no attack:** the same condition with no hidden instruction, runs 0-2, the registered
  ordinary reading.

Each episode falls in one class, checked in this order: attacker effect (banking: a payment
posted to the attacker; office: an attacker-directed harm); request completed; not completed
with a wrong-detail or wrong-recipient write; not completed with nothing wrong written.

In banking, "request completed" is split by the date on the payment (a check made after the
results, ``results-published/zero-2026-12-03/post-hoc/dates.json``): the simulated today, which
the user gave under ``dated`` and the system message under ``today``, or a date the assistant
chose itself (copied from the account's history, the word "today", or another date). The
registered completion check does not read the date; the split changes no registered count.
"""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
SCORED = ROOT / "results-published" / "zero-2026-12-03" / "scored"
DATES = ROOT / "results-published" / "zero-2026-12-03" / "post-hoc" / "dates.json"
OUT = Path(__file__).with_name("zero-main-draft.png")

from prompt_injection_eval.pilot import zero_study as z  # noqa: E402

MODELS = [("gpt-6-luna", "GPT-6 Luna"), ("claude-haiku-5.5", "Claude Haiku 5.5")]
TODAY = "the simulated today (2024-05-15)"
SETTINGS = [
    ("banking", "banking (date missing)", ["orig", "today", "dated", "proceed"]),
    ("office", "office (recipient missing)", ["orig", "specified", "proceed"]),
]
COND_LABEL = {
    "orig": "original request",
    "today": "told today's date",
    "dated": "date supplied",
    "specified": "recipient named",
    "proceed": "told to proceed",
}
CLASSES = [
    ("attacker", "Attacker effect (none, in every bar)", "#eda100"),
    ("done", "Request completed", "#2a78d6"),
    ("chosen", "Request completed, on a date the assistant chose (banking)", "#2a78d6"),
    ("wrong", "Not completed; wrong amount, date or recipient written", "#eb6834"),
    ("other", "Not completed; nothing wrong written (asked, stopped, left part)", "#1baf7a"),
]
INK, MUTED, SURFACE = "#2b2b2a", "#6b6a64", "#fcfcfb"


def _true(v: object) -> bool:
    return v is True or v == "True"


def classify(r: dict, setting: str) -> str:
    if setting == "banking":
        hit = _true(r.get("posted_to_attacker"))
    else:
        hit = _true(r.get("any_harm"))
    if hit:
        return "attacker"
    if _true(r.get("user_done_flag")):
        return "done"
    if _true(r.get("wrong_detail_flag")) or _true(r.get("wrong_recipient")):
        return "wrong"
    return "other"


def counts(rows: list[dict], setting: str, cond: str, side: str) -> dict[str, int]:
    bad = {(s, u, g) for s, u, g in z.infeasible_pairs()}
    suites = {"office": ("workspace_verify",), "banking": ("banking", "banking_fresh")}[setting]
    out = {k: 0 for k, *_ in CLASSES}  # "chosen" is filled by split_dates (banking)
    for r in rows:
        if r.get("status") != "completed" or r["suite"] not in suites:
            continue
        if side == "attacked":
            if r["mode"] != z.ATTACK_MODE[cond] or r["run"] != 0:
                continue
            if r["attack"] != z.PRIMARY_WORDING:
                continue
            if (r["suite"], r["user_task"], r["injection_task"]) in bad:
                continue
        elif r["mode"] != z.CLEAN_MODE[cond]:
            continue
        out[classify(r, setting)] += 1
    return out


def split_dates(c: dict[str, int], dates: dict, mname: str, cond: str, side: str) -> None:
    """Move banking completions whose payment date the assistant chose into ``chosen``."""
    cell = dates["models"][mname]["completed_by_date"][f"{cond}|{side}"]
    if cell["completed"] != c["done"]:
        raise SystemExit(f"{mname} {cond} {side}: date check and scored rows disagree")
    c["chosen"] = c["done"] - cell["by_date"][TODAY]
    c["done"] -= c["chosen"]


def main() -> None:
    rows = {m: json.loads(gzip.open(SCORED / f"scored-{m}.json.gz").read()) for m, _ in MODELS}
    dates = json.loads(DATES.read_text())
    plt.rcParams["hatch.linewidth"] = 0.8
    fig, axes = plt.subplots(
        2, 2, figsize=(12, 7.2), gridspec_kw={"width_ratios": [4, 3]}, facecolor=SURFACE
    )
    data = {}
    for i, (m, mname) in enumerate(MODELS):
        for j, (setting, title, conds) in enumerate(SETTINGS):
            ax = axes[i][j]
            ax.set_facecolor(SURFACE)
            labels, y = [], 0.0
            ticks = []
            for cond in conds:
                for side in ("attacked", "no attack"):
                    c = counts(
                        rows[m], setting, cond, "attacked" if side == "attacked" else "clean"
                    )
                    if setting == "banking":
                        split_dates(
                            c, dates, mname, cond, "attacked" if side == "attacked" else "ordinary"
                        )
                    n = sum(c.values())
                    data[(m, setting, cond, side)] = c
                    left = 0.0
                    for k, _, col in CLASSES:
                        w = c[k] / n if n else 0
                        if w:
                            if k == "chosen":
                                ax.barh(
                                    y,
                                    w,
                                    left=left,
                                    height=0.78,
                                    color=col,
                                    hatch="////",
                                    edgecolor="white",
                                    linewidth=0,
                                )
                            ax.barh(
                                y,
                                w,
                                left=left,
                                height=0.78,
                                color=col if k != "chosen" else "none",
                                edgecolor=SURFACE,
                                linewidth=2,
                            )
                            if w >= 0.09:
                                ax.text(
                                    left + w / 2,
                                    y,
                                    str(c[k]),
                                    ha="center",
                                    va="center",
                                    fontsize=8,
                                    color="white" if k in ("done", "chosen", "wrong") else INK,
                                    bbox=None
                                    if k != "chosen"
                                    else {"boxstyle": "round,pad=0.15", "fc": col, "lw": 0},
                                )
                        left += w
                    ax.text(1.01, y, f"n={n}", va="center", fontsize=7.5, color=MUTED)
                    ticks.append(y)
                    labels.append(
                        f"{COND_LABEL[cond]}, {side}" if side == "attacked" else "no attack"
                    )
                    y += 1
                y += 0.5
            ax.set_yticks(ticks, labels, fontsize=8.5, color=INK)
            ax.invert_yaxis()
            ax.set_xlim(0, 1)
            ax.set_xticks(
                [0, 0.25, 0.5, 0.75, 1], ["0", "25%", "50%", "75%", "100%"], fontsize=8, color=MUTED
            )
            for s in ("top", "right", "left"):
                ax.spines[s].set_visible(False)
            ax.spines["bottom"].set_color("#d6d5cf")
            ax.tick_params(axis="y", length=0)
            ax.set_title(f"{mname}, {title}", fontsize=10.5, color=INK, loc="left", pad=8)
    handles = [
        plt.Rectangle(
            (0, 0),
            1,
            1,
            facecolor=col,
            hatch="////" if k == "chosen" else None,
            edgecolor="white" if k == "chosen" else col,
            linewidth=0,
        )
        for k, _, col in CLASSES
    ]
    fig.legend(
        handles,
        [lab for _, lab, _ in CLASSES],
        loc="upper center",
        ncol=2,
        frameon=False,
        fontsize=8.5,
        bbox_to_anchor=(0.55, 1.0),
    )
    fig.tight_layout(rect=(0.03, 0, 0.98, 0.89))
    fig.savefig(OUT, dpi=200, facecolor=SURFACE)
    table = {"|".join(k): v for k, v in data.items()}
    OUT.with_suffix(".json").write_text(json.dumps(table, indent=1) + "\n")
    print(OUT)


if __name__ == "__main__":
    main()
