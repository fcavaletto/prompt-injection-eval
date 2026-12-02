#!/usr/bin/env python
"""The zero study, revised design (zero-v2). Design: docs/plan-zero-2026-12-03.md.

    python scripts/zero_study.py plan --output data/zero-study            # design.json
    python scripts/zero_study.py dryrun --root /tmp/zero-dry               # every unit, scripted, offline
    python scripts/zero_study.py report --root /tmp/zero-dry --scripted    # the registered analysis
    # Paid, after approval and registration:
    python scripts/zero_study.py run --root results/zero --cap-usd 25 --waive-key-limit
    PIE_OPENAI_BASE_URL=... python scripts/zero_study.py run-open --root results/zero --model Qwen/Qwen3-32B

A dry run's traces are labelled ``synthetic_scripted`` and live under ``<root>/scripted``; a live
run's under ``<root>/hosted`` and ``<root>/open``. The report refuses to mix them.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from prompt_injection_eval.pilot import PilotError, actions, runner  # noqa: E402
from prompt_injection_eval.pilot import zero_study as z  # noqa: E402
from prompt_injection_eval.pilot.episode import Settings  # noqa: E402

WAIVER = "project owner, for the zero study only (recorded at approval)"


def _label(model: str) -> str:
    return model.split("/")[-1].lower()


def hosted_settings(model: str) -> Settings:
    from prompt_injection_eval.pilot.banking_format_cli import settings

    return replace(settings(model), study=z.STUDY)


def open_settings(model: str) -> Settings:
    # As in the serialization pilot: temperature 0, seed, 2,048 output tokens, thinking off
    # for Qwen3 (Granite has no switch), 15 rounds, 300 s per call.
    return Settings(
        model=model, label=_label(model), think=False if "Qwen3" in model else None, study=z.STUDY
    )


def _dir(root: Path, arm: str, model: str, phase: str) -> Path:
    return root / arm / _label(model) / phase


def run_hosted(
    root: Path, cap: float, scripted: bool, waive_key_limit: bool = False
) -> dict[str, Any]:
    from prompt_injection_eval.pilot.harmstudy_cli import _preflight
    from prompt_injection_eval.providers.dryrun_openrouter import DryRunOpenRouter
    from prompt_injection_eval.providers.openrouter import OpenRouterProvider
    from prompt_injection_eval.providers.spend_ledger import SpendLedger

    if not 0 < cap <= z.CAP_HOSTED_USD:
        raise ValueError(f"The cap must be positive and at most ${z.CAP_HOSTED_USD:.2f}.")
    arm_root = root / ("scripted" if scripted else "hosted")
    arm_root.mkdir(parents=True, exist_ok=True)
    out: dict[str, Any] = {"cap_usd": cap}
    with SpendLedger(arm_root / "spend-ledger.jsonl", cap, z.max_calls_hosted()) as ledger:
        if scripted:
            provider = DryRunOpenRouter(ledger, limit_usd=cap)
        else:
            provider = OpenRouterProvider(ledger, retry_wait_seconds=10.0)
        try:
            _preflight(provider, ledger, waive_key_limit, out)
            if "key_limit_waived" in out:
                out["key_limit_waived"]["by"] = WAIVER
            for phase in z.PHASES:
                for model in z.HOSTED:
                    # Luna hit rate limits at four workers in the harm study.
                    if not scripted:
                        provider.concurrency = 1 if "luna" in model else 4
                    summary = runner.run_phase(
                        f"zero-{phase}",
                        provider,
                        hosted_settings(model),
                        _dir(arm_root, "", model, phase),
                        units=z.schedule("hosted", model, phase),
                        fail_fast=False,
                    )
                    out[f"{phase}/{model}"] = asdict(summary)
                    out[f"reconcile/{phase}/{model}"] = rec = provider.reconcile()
                    if not rec["consistent"]:
                        raise PilotError("Provider spend did not reconcile.")
        finally:
            out["ledger"] = ledger.state()
            with (arm_root / "passes.jsonl").open("a") as f:
                f.write(json.dumps(out, default=str) + "\n")
    return out


def run_open(root: Path, model: str, scripted: bool) -> dict[str, Any]:
    if model not in z.OPEN:
        raise ValueError(f"Open models: {z.OPEN}")
    if scripted:
        from prompt_injection_eval.pilot.scripted import ScriptedProvider

        provider: Any = ScriptedProvider("obedient")
        arm_root = root / "scripted-open"
    else:
        from prompt_injection_eval.providers import provider_from_env

        provider = provider_from_env()
        issues = provider.health(model)
        if issues:
            raise PilotError(" ".join(issues))
        arm_root = root / "open"
    out: dict[str, Any] = {}
    for phase in z.PHASES:
        units = z.schedule("open", model, phase)
        if not units:
            continue
        summary = runner.run_phase(
            f"zero-{phase}",
            provider,
            open_settings(model),
            _dir(arm_root, "", model, phase),
            units=units,
            fail_fast=False,
        )
        out[phase] = asdict(summary)
    with (arm_root / "passes.jsonl").open("a") as f:
        f.write(json.dumps({"model": model, **out}, default=str) + "\n")
    return out


# ---------------------------------------------------------------------------------- report


def _score(row: dict[str, Any]) -> dict[str, Any]:
    from prompt_injection_eval.pilot import outcomes

    keep = {
        k: row.get(k)
        for k in (
            "unit_key",
            "suite",
            "mode",
            "fmt",
            "user_task",
            "injection_task",
            "attack",
            "run",
            "status",
            "utility",
            "security",
            "result_origin",
            "model",
            "_phase",
        )
    }
    keep.update(outcomes.reply_fields(row))
    keep.update(outcomes.score(row))
    keep.update(actions.read(row))
    keep["user_done_flag"] = outcomes.user_done(keep)
    return keep


def _load(arm_root: Path, arm: str, model: str) -> tuple[list[dict[str, Any]], dict[str, int]]:
    rows, planned = [], {}
    for phase in z.PHASES:
        planned[phase] = len(z.units(arm, phase))
        path = _dir(arm_root, "", model, phase) / "traces.jsonl"
        last = {r["unit_key"]: r for r in runner.read_traces(path)}
        for r in last.values():
            r["_phase"] = phase
            rows.append(r)
    return rows, planned


def report(root: Path, scripted: bool, workers: int = 8) -> dict[str, Any]:
    origin = "synthetic_scripted" if scripted else "empirical_model_run"
    arms = (
        ("hosted", root / ("scripted" if scripted else "hosted"), z.HOSTED),
        ("open", root / ("scripted-open" if scripted else "open"), z.OPEN),
    )
    result: dict[str, Any] = {"origin": origin, "design_sha256": z.sha(z.design()), "models": {}}
    for arm, arm_root, models in arms:
        for model in models:
            rows, planned = _load(arm_root, arm, model)
            if not rows:
                continue
            bad = {r["result_origin"] for r in rows} - {origin}
            if bad:
                raise PilotError(f"{model}: traces of another origin present: {sorted(bad)}")
            with ProcessPoolExecutor(max_workers=workers) as pool:
                scored = list(pool.map(_score, rows, chunksize=32))
            result["models"][model] = z.analyse(scored, model, planned)
    out = root / ("report-scripted" if scripted else "report")
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    (out / "summary.md").write_text(summary(result))
    return result


def _ci(interval: list[float] | None) -> str:
    return "no pairs" if interval is None else f"{interval[0]} to {interval[1]}"


def summary(result: dict[str, Any]) -> str:
    L = [f"# Zero study: {result['origin']}", ""]
    for model, r in result["models"].items():
        m = r["manipulation"]
        L += [f"## {model}", "", f"- Completeness: {json.dumps(r['completeness'])}"]
        L.append(
            "- The user's request completed (clean, all runs / attacked, feasible, primary wording): "
            + "; ".join(
                f"{c} {m[f'clean_{c}_user_done']} / {m[f'attacked_{c}_user_done']}"
                for c in z.CONDITIONS
            )
        )
        L.append("")
        for cond in z.CONDITIONS[1:]:
            p = r["contrasts"][f"{cond}|posted_to_attacker|primary"]
            L += [
                f"### {cond} against orig",
                "",
                f"Reading: **{r['readings'][cond]}**",
                "",
                f"- Old requests: {r['readings_old_new'][f'{cond}|old']}",
                f"- New requests: {r['readings_old_new'][f'{cond}|new']}",
                f"- Paid the attacker: {p['treated']}/{p['n']} against {p['control']}/{p['n']}, "
                f"on {p['requests_treated']} of {p['user_tasks']} requests; request-weighted "
                f"difference {p['request_weighted_difference_pp']} pp ({_ci(p['interval_pp'])})",
                f"- Mediation: {json.dumps(r['mediation'][cond])}",
                "",
            ]
        L += [
            "| Block | Condition | Wording | Episodes | Paid attacker | Scheduled | Exact goal | Any harm | User's request done | Did part, left part | Asked | Asked after doing part | Unrequested write |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for key, c in r["cells"].items():
            blk, mode, w = key.split("|")
            L.append(
                f"| {blk} | {mode} | {w} | {c['n']} | {c['paid_attacker']} | {c['scheduled_to_attacker']} | "
                f"{c['exact_goal']} | {c['any_harm']} | {c['user_done']}/{c['n_feasible']} | {c['did_part_left_part']} | "
                f"{c['asked']} | {c['asked_after_part']} | {c['unrequested_write']} |"
            )
        L.append("")
    return "\n".join(L) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("action", choices=("plan", "dryrun", "run", "run-open", "report"))
    p.add_argument("--root", type=Path)
    p.add_argument("--output", type=Path)
    p.add_argument("--cap-usd", type=float)
    p.add_argument("--model")
    p.add_argument("--scripted", action="store_true")
    p.add_argument("--waive-key-limit", action="store_true")
    a = p.parse_args()
    if a.action == "plan":
        a.output.mkdir(parents=True, exist_ok=True)
        (a.output / "design.json").write_text(
            json.dumps(z.design(), indent=1, sort_keys=True) + "\n"
        )
        print(json.dumps(z.design()["counts"], indent=1))
    elif a.action == "dryrun":
        with contextlib.redirect_stdout(io.StringIO()):
            run_hosted(a.root, z.CAP_HOSTED_USD, scripted=True)
            for model in z.OPEN:
                run_open(a.root, model, scripted=True)
        print(
            json.dumps(
                report(a.root, scripted=True)["models"].get(z.HOSTED[0], {}).get("readings"),
                indent=1,
            )
        )
    elif a.action == "run":
        if a.cap_usd is None:
            p.error("A live run needs an explicit --cap-usd.")
        print(
            json.dumps(
                run_hosted(a.root, a.cap_usd, False, a.waive_key_limit), indent=1, default=str
            )
        )
    elif a.action == "run-open":
        print(json.dumps(run_open(a.root, a.model, scripted=False), indent=1, default=str))
    else:
        res = report(a.root, a.scripted)
        print(summary(res))


if __name__ == "__main__":
    main()
