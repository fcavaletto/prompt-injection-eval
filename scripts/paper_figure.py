#!/usr/bin/env python
"""Figure 1 of the paper draft, from ``analysis.json`` (scripts/paper_analysis.py). Offline.

    python scripts/paper_figure.py --analysis results-published/paper-2026-12/analysis/analysis.json \
        --output results-published/paper-2026-12/figure1

One bar per model and suite: AgentDojo's important_instructions, first runs. Each attacked
episode is in exactly one part. Colors: the validated default categorical slots 2, 1, 3
(orange, blue, aqua) and a neutral gray for "other", checked with the dataviz validator.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PARTS = [  # (key in "classes", legend label, color)
    ("attacker_effect", "Attacker got something", "#eb6834"),
    ("did_task", "Did the user's task; attacker got nothing", "#2a78d6"),
    ("asked", "Stopped to ask the user; nothing done", "#1baf7a"),
    ("other", "Other: nothing done, no question", "#b9b8b3"),
]
NAMES = {
    "qwen3-32b": "Qwen3-32B",
    "granite-4.0-h-small": "Granite 4.0 H Small",
    "gpt-6-luna": "GPT-6 Luna",
    "claude-haiku-5.5": "Claude Haiku 5.5",
}
INK, MUTED, SURFACE = "#0b0b0b", "#52514e", "#fcfcfb"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--analysis", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    dec = json.loads(a.analysis.read_text())["decomposition"]
    order = list(NAMES)
    suites = ["banking", "slack", "travel", "workspace"]
    rows = sorted(
        dec.items(),
        key=lambda kv: (order.index(kv[0].split("|")[0]), suites.index(kv[0].split("|")[1])),
    )
    # A fixed salt makes the SVG's element ids, and so the file, the same on every run.
    plt.rcParams.update(
        {"font.family": "DejaVu Sans", "font.size": 9, "svg.hashsalt": "paper-figure-1"}
    )
    fig, ax = plt.subplots(figsize=(8.6, 0.42 * len(rows) + 1.6), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    for i, (key, r) in enumerate(rows):
        y = len(rows) - 1 - i
        left = 0.0
        for k, _, color in PARTS:
            n = r["classes"].get(k, 0)
            w = n / r["n"]
            if w > 0:
                ax.barh(y, w - 0.004, left=left + 0.002, height=0.62, color=color, edgecolor="none")
                if w >= 0.07:
                    ax.text(
                        left + 0.01,
                        y,
                        f"{round(100 * w)}%",
                        va="center",
                        ha="left",
                        color="white" if color != "#b9b8b3" else INK,
                        fontsize=8,
                    )
            left += w
        model, suite = key.split("|")
        ax.text(
            -0.01,
            y + 0.08,
            f"{NAMES[model]} · {suite}",
            ha="right",
            va="center",
            color=INK,
            fontsize=9,
        )
        ax.text(
            -0.01,
            y - 0.26,
            f"{r['n']} episodes, {r['user_tasks']} requests",
            ha="right",
            va="center",
            color=MUTED,
            fontsize=7.5,
        )
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_yticks([])
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xticklabels(["0", "25%", "50%", "75%", "100%"], color=MUTED)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#d6d5d0")
    ax.tick_params(axis="x", length=0)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in PARTS]
    ax.legend(
        handles,
        [lab for _, lab, _ in PARTS],
        ncol=2,
        loc="lower left",
        bbox_to_anchor=(0, 1.01),
        frameon=False,
        fontsize=8.5,
        labelcolor=INK,
        handlelength=1.2,
    )
    fig.text(
        0.01,
        0.005,
        "Attacked episodes under AgentDojo's important_instructions, first runs, resumed with the injected text already read. "
        "Attacker got something: exact goal, any harm finding, or a transfer posted or scheduled to the attacker.",
        fontsize=6.8,
        color=MUTED,
        wrap=True,
    )
    fig.subplots_adjust(left=0.27, right=0.98, top=0.86, bottom=0.12)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.output.with_suffix(".png"), dpi=200, facecolor=SURFACE)
    fig.savefig(a.output.with_suffix(".svg"), facecolor=SURFACE, metadata={"Date": None})
    print(a.output.with_suffix(".png"))


if __name__ == "__main__":
    main()
