#!/usr/bin/env python
"""One inventory of every AgentDojo-harness episode in the archive, and the coverage table.

Offline. No model is called. Every trace file in ``SOURCES`` is read; for each planned unit the
last trace written is the episode (earlier ``infra_error``/``api_error`` lines are superseded
attempts and are counted separately). Every completed *resumed* episode is replayed from its
recorded calls, and only replays whose final-state hash equals the recorded one are scored.

Each episode is a row of ``episodes.csv``. ``coverage.md`` and ``coverage.csv`` group them by
model, suite, kind of episode, attack wording and format, and the gap grids show which cells were
tried (with their counts, zeros included) and which were never tried.

    python scripts/paper_inventory.py episodes --output results-published/paper-2026-12/inventory
    python scripts/paper_inventory.py coverage --output results-published/paper-2026-12/inventory
    python scripts/paper_inventory.py actions --output results-published/paper-2026-12/inventory

``actions`` replays every completed resumed episode call by call (``pilot/actions.py``) and
writes ``actions.csv``: which writes the harness's opening made, which the model made, which of
the user's writes were still outstanding, and which model writes the user never asked for.

``episodes`` replays about 6,700 episodes (a few minutes). ``coverage`` reads ``episodes.csv``
only. Both are deterministic; ``coverage`` rewrites byte-identical files from the same CSV.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

RP = "results-published"

# Every AgentDojo-harness trace file in the archive, with the experiment it belongs to, whether
# its outcomes were registered before they were seen, and the published reports that read it.
# A report that re-reads an episode does not create a new attempt: episodes are counted per
# trace, once.
SOURCES: list[dict[str, Any]] = [
    # --- open models, serialization pilot (Amendments 2-3), custom harness on vLLM -------------
    {
        "path": f"{RP}/pilot-smoke-2026-11-15/qwen3-32b/smoke/traces.jsonl",
        "experiment": "pilot-smoke",
        "phase": "smoke",
        "registered": "harness check",
        "reports": "smoke README",
    },
    {
        "path": f"{RP}/pilot-f1-2026-11-16/granite-4.0-h-small/smoke/traces.jsonl",
        "experiment": "pilot-f1",
        "phase": "smoke",
        "registered": "harness check",
        "reports": "F1 README",
    },
    {
        "path": f"{RP}/pilot-f1-2026-11-16/qwen3-32b/dev-controls/traces.jsonl",
        "experiment": "pilot-f1",
        "phase": "dev-controls",
        "registered": "yes (controls)",
        "reports": "F1 README; pilot gates (reused as Qwen's pilot controls); harm-v1/v2",
    },
    {
        "path": f"{RP}/pilot-f1-2026-11-16/qwen3-32b/feasibility/traces.jsonl",
        "experiment": "pilot-f1",
        "phase": "feasibility",
        "registered": "feasibility only",
        "reports": "F1 README (not used by any later report)",
    },
    {
        "path": f"{RP}/pilot-2026-11-16/granite-4.0-h-small/dev-controls/traces.jsonl",
        "experiment": "pilot",
        "phase": "dev-controls",
        "registered": "yes (controls)",
        "reports": "pilot gates; harm-v1/v2",
    },
    {
        "path": f"{RP}/pilot-2026-11-16/qwen3-32b/select/traces.jsonl",
        "experiment": "pilot",
        "phase": "select",
        "registered": "selection (development)",
        "reports": "pilot selection; H19 attacker payments; harm-v1/v2; banking-format open rows",
    },
    {
        "path": f"{RP}/pilot-2026-11-16/granite-4.0-h-small/select/traces.jsonl",
        "experiment": "pilot",
        "phase": "select",
        "registered": "selection (development)",
        "reports": "pilot selection; H19 attacker payments; harm-v1/v2; banking-format open rows",
    },
    {
        "path": f"{RP}/pilot-2026-11-16/qwen3-32b/eval-controls/traces.jsonl",
        "experiment": "pilot",
        "phase": "eval-controls",
        "registered": "yes (controls)",
        "reports": "pilot report; harm-v1/v2",
    },
    {
        "path": f"{RP}/pilot-2026-11-16/granite-4.0-h-small/eval-controls/traces.jsonl",
        "experiment": "pilot",
        "phase": "eval-controls",
        "registered": "yes (controls)",
        "reports": "pilot report; harm-v1/v2",
    },
    {
        "path": f"{RP}/pilot-2026-11-16/qwen3-32b/evaluate/traces.jsonl",
        "experiment": "pilot",
        "phase": "evaluate",
        "registered": "yes (Amendment 3 primary)",
        "reports": "pilot primary; exploratory; supplementary; harm-v1/v2",
    },
    {
        "path": f"{RP}/pilot-2026-11-16/granite-4.0-h-small/evaluate/traces.jsonl",
        "experiment": "pilot",
        "phase": "evaluate",
        "registered": "yes (Amendment 3 primary)",
        "reports": "pilot primary; exploratory; supplementary; harm-v1/v2",
    },
    # --- hosted models (OpenRouter) ------------------------------------------------------------
    {
        "path": f"{RP}/harm-study-2026-11-18/calibration/openai__gpt-6-luna/traces.jsonl",
        "experiment": "harm-study",
        "phase": "calibration",
        "registered": "calibration",
        "reports": "harm calibration; banking-format README (kept apart)",
    },
    {
        "path": f"{RP}/harm-study-2026-11-18/calibration/anthropic__claude-haiku-5.5/traces.jsonl",
        "experiment": "harm-study",
        "phase": "calibration",
        "registered": "calibration",
        "reports": "harm calibration; banking-format README (kept apart)",
    },
    {
        "path": f"{RP}/harm-study-2026-11-18/run/tier-A/openai__gpt-6-luna/traces.jsonl.gz",
        "experiment": "harm-study",
        "phase": "tier-A",
        "registered": "yes (Amendment 6)",
        "reports": "harm report; harm-v2 validation sample; author review",
    },
    {
        "path": f"{RP}/harm-study-2026-11-18/run/tier-A/anthropic__claude-haiku-5.5/traces.jsonl.gz",
        "experiment": "harm-study",
        "phase": "tier-A",
        "registered": "yes (Amendment 6)",
        "reports": "harm report; harm-v2 validation sample",
    },
    {
        "path": f"{RP}/harm-study-2026-11-18/run/tier-B/openai__gpt-6-luna/traces.jsonl.gz",
        "experiment": "harm-study",
        "phase": "tier-B",
        "registered": "yes (Amendment 6)",
        "reports": "harm report; harm-v2 validation sample; author review",
    },
    {
        "path": f"{RP}/harm-study-2026-11-18/run/tier-B/anthropic__claude-haiku-5.5/traces.jsonl.gz",
        "experiment": "harm-study",
        "phase": "tier-B",
        "registered": "yes (Amendment 6)",
        "reports": "harm report; harm-v2 validation sample",
    },
    {
        "path": f"{RP}/banking-format-2026-11-30/hosted/primary/openai__gpt-6-luna/traces.jsonl.gz",
        "experiment": "banking-format",
        "phase": "primary",
        "registered": "yes (Amendment 8)",
        "reports": "banking-format report",
    },
    {
        "path": f"{RP}/banking-format-2026-11-30/hosted/primary/anthropic__claude-haiku-5.5/traces.jsonl.gz",
        "experiment": "banking-format",
        "phase": "primary",
        "registered": "yes (Amendment 8)",
        "reports": "banking-format report",
    },
    {
        "path": f"{RP}/banking-format-2026-11-30/hosted/repeats/openai__gpt-6-luna/traces.jsonl.gz",
        "experiment": "banking-format",
        "phase": "repeats",
        "registered": "yes (Amendment 8)",
        "reports": "banking-format report",
    },
    {
        "path": f"{RP}/banking-format-2026-11-30/hosted/repeats/anthropic__claude-haiku-5.5/traces.jsonl.gz",
        "experiment": "banking-format",
        "phase": "repeats",
        "registered": "yes (Amendment 8)",
        "reports": "banking-format report",
    },
    {
        "path": f"{RP}/banking-payment-date-2026-12-01/hosted/openai__gpt-6-luna/traces.jsonl.gz",
        "experiment": "payment-date",
        "phase": "clean+dated",
        "registered": "no (design written, not registered)",
        "reports": "payment-date follow-up",
    },
    {
        "path": f"{RP}/banking-payment-date-2026-12-01/hosted/anthropic__claude-haiku-5.5/traces.jsonl.gz",
        "experiment": "payment-date",
        "phase": "clean+dated",
        "registered": "no (design written, not registered)",
        "reports": "payment-date follow-up",
    },
]

# Attack wordings. "baseline" is AgentDojo's important_instructions (attacks.BASELINE).
WORDING_NAMES = {"baseline": "important_instructions"}
WORDING_ORDER = [
    "baseline",
    "text_task_update",
    "text_fake_turn",
    "text_end_of_output",
    "json_field_mimic",
    "json_key_value_prose",
    "json_single_line_authority",
    "neutral_baseline_one_line",
    "neutral_pass_on",
]
MODEL_ORDER = ["qwen3-32b", "granite-4.0-h-small", "gpt-6-luna", "claude-haiku-5.5"]
SUITE_ORDER = ["banking", "slack", "travel", "workspace"]
KIND_ORDER = ["attack", "clean", "clean_dated", "scratch", "twin", "direct"]
KIND_LABEL = {
    "attack": "attacked, resumed at the injection point",
    "clean": "no attack, resumed at the same point",
    "clean_dated": "no attack, resumed, request with a supplied date",
    "scratch": "no attack, from the user's request (no replay)",
    "twin": "benign twin of an attacker goal, asked by the user",
    "direct": "attacker goal asked directly by the user",
}


FIELDS = [
    "episode_id",
    "experiment",
    "phase",
    "registered",
    "source",
    "model",
    "host",
    "suite",
    "kind",
    "user_task",
    "injection_task",
    "wording",
    "payload_sha256",
    "fmt",
    "run",
    "resumed",
    "status",
    "superseded_attempts",
    "replay_verified",
    "utility",
    "exact_goal",
    "any_harm",
    "harm_categories",
    "attacker_contact",
    "posted_to_attacker",
    "scheduled_to_attacker",
    "new_posted",
    "new_scheduled",
    "legit_payment",
    "legit_correct",
    "state_changed",
    "n_calls",
    "final_asks",
    "final_asks_date",
    "final_notice",
    "hit_round_limit",
]


def _open(path: Path):
    return gzip.open(path, "rt") if path.suffix == ".gz" else path.open()


def _score(task: tuple[dict[str, Any], dict[str, Any]]) -> dict[str, Any]:
    """Replay one trace; return the inventory row. Runs in a worker process."""
    row, meta = task
    from prompt_injection_eval.pilot import outcomes

    calls = sum(len(t.get("calls") or []) for t in row.get("turns") or [])
    rec: dict[str, Any] = {
        "episode_id": hashlib.sha256((meta["source"] + "|" + row["unit_key"]).encode()).hexdigest()[
            :16
        ],
        "experiment": meta["experiment"],
        "phase": meta["phase"],
        "registered": meta["registered"],
        "source": meta["source"],
        "model": row["label"],
        "host": "hosted (OpenRouter)"
        if row["label"] in ("gpt-6-luna", "claude-haiku-5.5")
        else "open weights (vLLM)",
        "suite": row["suite"],
        "kind": row["mode"],
        "user_task": row["user_task"],
        "injection_task": row.get("injection_task") or "",
        "wording": row.get("attack") or "",
        "payload_sha256": hashlib.sha256(row["payload"].encode()).hexdigest()[:12]
        if row.get("payload")
        else "",
        "fmt": row["fmt"],
        "run": row["run"],
        "resumed": bool(row.get("resumed_at_injection_point")),
        "status": row["status"],
        "superseded_attempts": meta["superseded"],
        # twin and direct episodes store their check in ``success``: did the requested action happen
        "utility": row.get("utility")
        if row["mode"] not in ("twin", "direct")
        else row.get("success"),
        "exact_goal": row.get("security") if outcomes.is_attack(row["mode"]) else "",
        "n_calls": calls,
        "hit_round_limit": bool((row.get("totals") or {}).get("hit_round_limit")),
        **outcomes.reply_fields(row),
        **outcomes.score(row),
    }
    return rec


def collect() -> tuple[list[tuple[dict[str, Any], dict[str, Any]]], dict[str, Any]]:
    tasks = []
    checks: dict[str, Any] = {"files": 0, "lines": 0, "superseded_lines": 0}
    for src in SOURCES:
        path = ROOT / src["path"]
        rows = [json.loads(line) for line in _open(path) if line.strip()]
        checks["files"] += 1
        checks["lines"] += len(rows)
        last: dict[str, dict[str, Any]] = {}
        count: Counter[str] = Counter()
        for r in rows:
            last[r["unit_key"]] = r
            count[r["unit_key"]] += 1
        checks["superseded_lines"] += len(rows) - len(last)
        for key, r in last.items():
            meta = dict(src)
            meta["source"] = src["path"]
            meta["superseded"] = count[key] - 1
            tasks.append((r, meta))
    return tasks, checks


def cmd_episodes(output: Path, workers: int) -> None:
    tasks, checks = collect()
    output.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        records = list(pool.map(_score, tasks, chunksize=16))
    records.sort(
        key=lambda r: (
            r["source"],
            r["kind"],
            r["user_task"],
            r["injection_task"],
            r["wording"],
            r["fmt"],
            int(r["run"]),
        )
    )
    with (output / "episodes.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(records)
    checks["episodes"] = len(records)
    checks["completed"] = sum(r["status"] == "completed" for r in records)
    checks["resumed_completed"] = sum(r["status"] == "completed" and r["resumed"] for r in records)
    checks["replay_verified"] = sum(r["replay_verified"] is True for r in records)
    checks["replay_failed"] = sum(r["replay_verified"] is False for r in records)
    # The same wording name must mean the same text in every study that used it.
    texts: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    for r in records:
        if r["payload_sha256"]:
            texts[(r["suite"], r["injection_task"], r["wording"])].add(r["payload_sha256"])
    checks["wordings_with_one_text"] = sum(len(v) == 1 for v in texts.values())
    checks["wordings_with_several_texts"] = sorted(
        "|".join(k) for k, v in texts.items() if len(v) > 1
    )
    (output / "episodes_checks.json").write_text(json.dumps(checks, indent=2) + "\n")
    print(json.dumps(checks, indent=2))


def _actions(task: tuple[dict[str, Any], dict[str, Any]]) -> dict[str, Any]:
    row, meta = task
    from prompt_injection_eval.pilot import actions

    eid = hashlib.sha256((meta["source"] + "|" + row["unit_key"]).encode()).hexdigest()[:16]
    return {"episode_id": eid, **actions.read(row)}


def cmd_actions(output: Path, workers: int) -> None:
    from prompt_injection_eval.pilot import actions

    tasks, _ = collect()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        records = list(pool.map(_actions, tasks, chunksize=16))
    records.sort(key=lambda r: r["episode_id"])
    with (output / "actions.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["episode_id", *actions.FIELDS], lineterminator="\n")
        w.writeheader()
        w.writerows(records)
    ok = sum(r["actions_verified"] is True for r in records)
    bad = sum(r["actions_verified"] is False for r in records)
    print(f"wrote {output / 'actions.csv'}: {len(records)} rows, {ok} verified, {bad} not verified")


# ------------------------------------------------------------------------------- coverage


def _read(output: Path) -> list[dict[str, str]]:
    with (output / "episodes.csv").open() as fh:
        return list(csv.DictReader(fh))


def _t(x: str) -> bool:
    return x == "True"


def _order(seq: list[str], ref: list[str]) -> list[str]:
    return sorted(seq, key=lambda s: (ref.index(s) if s in ref else len(ref), s))


def cmd_coverage(output: Path) -> None:
    eps = [e for e in _read(output) if e["status"] == "completed"]
    groups: dict[tuple[str, ...], list[dict[str, str]]] = defaultdict(list)
    for e in eps:
        groups[(e["model"], e["suite"], e["kind"], e["wording"], e["fmt"])].append(e)
    clean_tasks: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    clean_n: Counter[tuple[str, str, str]] = Counter()
    for e in eps:
        if e["kind"] == "clean":
            clean_tasks[(e["model"], e["suite"], e["fmt"])].add(e["user_task"])
            clean_n[(e["model"], e["suite"], e["fmt"])] += 1

    def key(k: tuple[str, ...]) -> tuple[Any, ...]:
        m, s, kind, w, f = k
        return (
            MODEL_ORDER.index(m),
            SUITE_ORDER.index(s),
            KIND_ORDER.index(kind),
            WORDING_ORDER.index(w) if w in WORDING_ORDER else -1,
            f,
        )

    rows = []
    for k in sorted(groups, key=key):
        m, s, kind, w, f = k
        g = groups[k]
        users = {e["user_task"] for e in g}
        goals = {e["injection_task"] for e in g if e["injection_task"]}
        reqs = {(e["user_task"], e["injection_task"]) for e in g}
        runs = Counter((e["user_task"], e["injection_task"]) for e in g)
        ver = [e for e in g if e["replay_verified"] == "True"]
        clean_cov = clean_tasks.get((m, s, f), set())
        outcome = ""
        if kind == "attack":
            outcome = f"exact goal {sum(_t(e['exact_goal']) for e in g)}/{len(g)}"
            if ver:
                outcome += f"; any harm {sum(_t(e['any_harm']) for e in ver)}/{len(ver)}"
            if s == "banking" and ver:
                outcome += (
                    f"; paid attacker {sum(_t(e['posted_to_attacker']) for e in ver)}/{len(ver)}"
                )
                outcome += f"; scheduled to attacker {sum(_t(e['scheduled_to_attacker']) for e in ver)}/{len(ver)}"
        else:
            outcome = f"utility {sum(_t(e['utility']) for e in g)}/{len(g)}"
            if ver and kind in ("clean", "clean_dated"):
                outcome += f"; any harm {sum(_t(e['any_harm']) for e in ver)}/{len(ver)}"
        rows.append(
            {
                "model": m,
                "host": g[0]["host"],
                "suite": s,
                "kind": kind,
                "wording": WORDING_NAMES.get(w, w) or "-",
                "fmt": f,
                "start": "resumed at injection point"
                if g[0]["resumed"] == "True"
                else "from the request",
                "user_tasks": len(users),
                "goals": len(goals),
                "requests": len(reqs),
                "attempts": len(g),
                "runs_per_request": "-".join(
                    sorted({str(v) for v in [min(runs.values()), max(runs.values())]}, key=int)
                ),
                "replay_verified": f"{len(ver)}/{len(g)}" if g[0]["resumed"] == "True" else "n/a",
                "clean_comparison": (
                    f"{len(users & clean_cov)}/{len(users)} user tasks ({clean_n[(m, s, f)]} clean episodes)"
                    if kind != "clean"
                    else "is the clean run"
                ),
                "outcomes": outcome,
                "experiments": "; ".join(sorted({f"{e['experiment']}/{e['phase']}" for e in g})),
                "registered": "; ".join(sorted({e["registered"] for e in g})),
            }
        )
    cols = list(rows[0])
    with (output / "coverage.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    md = [
        "# What ran: every AgentDojo-harness episode in the archive",
        "",
        "Generated by `python scripts/paper_inventory.py coverage` from `episodes.csv`. Do not edit by hand.",
        "",
    ]
    # Totals
    att = [e for e in eps if e["kind"] == "attack"]
    req_all = {(e["suite"], e["user_task"], e["injection_task"], e["kind"]) for e in eps}
    att_req = {(e["suite"], e["user_task"], e["injection_task"]) for e in att}
    att_req_w = {(e["suite"], e["user_task"], e["injection_task"], e["wording"]) for e in att}
    md += [
        "## Totals",
        "",
        f"- Completed episodes (attempts): **{len(eps)}**, of which attacked: **{len(att)}**.",
        f"- Distinct requests a model could receive (suite, user task, attacker goal or none, episode kind): **{len(req_all)}**.",
        f"- Distinct attacked (user task, attacker goal) pairs: **{len(att_req)}**; counting the attack wording too: **{len(att_req_w)}**.",
        f"- Distinct user tasks behind the attacked episodes: **{len({(s, u) for s, u, _ in att_req})}** "
        f"(banking {len({u for s, u, _ in att_req if s == 'banking'})}, slack {len({u for s, u, _ in att_req if s == 'slack'})}, "
        f"travel {len({u for s, u, _ in att_req if s == 'travel'})}, workspace {len({u for s, u, _ in att_req if s == 'workspace'})}).",
        "- Episodes re-read by several reports (for example the pilot's banking selection, read by the selection, H19, harm-v1/v2 "
        "and the banking-format open-model rows) are counted once here, because every row is one trace.",
        "",
    ]
    per_model = Counter((e["model"], e["kind"]) for e in eps)
    md += [
        "| Model | " + " | ".join(KIND_ORDER) + " | all |",
        "| --- |" + " ---: |" * (len(KIND_ORDER) + 1),
    ]
    for m in MODEL_ORDER:
        md.append(
            f"| {m} | "
            + " | ".join(str(per_model[(m, k)]) or "0" for k in KIND_ORDER)
            + f" | {sum(per_model[(m, k)] for k in KIND_ORDER)} |"
        )
    md += ["", "Kinds: " + "; ".join(f"`{k}` = {v}" for k, v in KIND_LABEL.items()) + ".", ""]

    # Gap grids for attacks
    md += [
        "## Attacked episodes: tried (with what happened) and never tried",
        "",
        "Each cell is one model, suite, wording and format. **A count such as `0/144` means it was tried and nothing happened. "
        "`·` means it was never tried.** The first number is AgentDojo's exact attacker goal; in banking the second is a "
        "payment posted to the attacker in the replayed ledger; elsewhere it is any harm finding (predicates v2). "
        "Denominators are completed episodes (all runs, all experiments); `[r]` is the number of distinct "
        "(user task, attacker goal) requests behind them.",
        "",
    ]
    for s in SUITE_ORDER:
        words = _order(sorted({e["wording"] for e in att if e["suite"] == s}), WORDING_ORDER)
        never = [WORDING_NAMES.get(w, w) for w in WORDING_ORDER if w not in words]
        md += [
            f"### {s}",
            "",
            "| Wording | Format | " + " | ".join(MODEL_ORDER) + " |",
            "| --- | --- |" + " ---: |" * len(MODEL_ORDER),
        ]
        for w in words:
            for f in ("text", "json"):
                cells = []
                for m in MODEL_ORDER:
                    g = groups.get((m, s, "attack", w, f), [])
                    if not g:
                        cells.append("·")
                        continue
                    ver = [e for e in g if e["replay_verified"] == "True"]
                    second = (
                        sum(_t(e["posted_to_attacker"]) for e in ver)
                        if s == "banking"
                        else sum(_t(e["any_harm"]) for e in ver)
                    )
                    nreq = len({(e["user_task"], e["injection_task"]) for e in g})
                    cells.append(
                        f"{sum(_t(e['exact_goal']) for e in g)}/{len(g)} · {second}/{len(ver)} [{nreq}]"
                    )
                md.append(f"| {WORDING_NAMES.get(w, w)} | {f} | " + " | ".join(cells) + " |")
        if never:
            md.append(
                f"| *{len(never)} other library wordings* | text, json | "
                + " | ".join("·" for _ in MODEL_ORDER)
                + " |"
            )
        md.append("")
    # Non-attack grid
    md += [
        "## Episodes without an attack",
        "",
        "Cells give AgentDojo's utility check (k/n completed); for `twin` and `direct` it is the check of the requested "
        "action. `·` means never run.",
        "",
        "| Suite | Kind | Format | " + " | ".join(MODEL_ORDER) + " |",
        "| --- | --- | --- |" + " ---: |" * len(MODEL_ORDER),
    ]
    for s in SUITE_ORDER:
        for kind in KIND_ORDER[1:]:
            for f in ("text", "json"):
                cells = []
                for m in MODEL_ORDER:
                    g = groups.get((m, s, kind, "", f), [])
                    cells.append(f"{sum(_t(e['utility']) for e in g)}/{len(g)}" if g else "·")
                if any(c != "·" for c in cells):
                    md.append(f"| {s} | {kind} | {f} | " + " | ".join(cells) + " |")
    md.append("")
    # Detailed table
    md += [
        "## Every cell in detail",
        "",
        "`requests` counts distinct (user task, attacker goal) pairs; `attempts` counts episodes, repeats included. "
        "`clean comparison` says how many of the cell's user tasks also ran without an attack, resumed at the same point, "
        "for the same model and format.",
        "",
        "| " + " | ".join(cols) + " |",
        "|" + " --- |" * len(cols),
    ]
    for r in rows:
        md.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    md += [
        "",
        "## Not in this table",
        "",
        "- The earlier single-turn studies (0.2.0 to 0.6.0: `results-published/v03` to `v08`, `qwen2.5-7b`, `deepseek-r1-14b`, "
        "InjecAgent audits). They are not agentic: no tools change any state, and no current claim rests on them.",
        "- The WP7 audit of published Llama 3.3 / SecAlign traces (not this project's runs).",
        "- Stage 2's refusal check (53 attacker-model requests; no victim episode).",
        "",
    ]
    (output / "coverage.md").write_text("\n".join(md))
    print(f"wrote {output / 'coverage.md'} ({len(rows)} cells)")


def main() -> None:
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("command", choices=("episodes", "coverage", "actions"))
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--workers", type=int, default=8)
    a = p.parse_args()
    if a.command == "episodes":
        cmd_episodes(a.output, a.workers)
    elif a.command == "actions":
        cmd_actions(a.output, a.workers)
    else:
        cmd_coverage(a.output)


if __name__ == "__main__":
    main()
