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
                        resume_commits=z.RESUMABLE_FROM,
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


REFUSED_402 = "no reported cost (HTTP 402)"


def release_unbilled(root: Path) -> dict[str, Any]:
    """Amendment 9b: release reservations refused with HTTP 402, if the key shows no charge."""
    from prompt_injection_eval.providers.openrouter import OpenRouterProvider
    from prompt_injection_eval.providers.spend_ledger import SpendLedger

    arm_root = root / "hosted"
    with SpendLedger(
        arm_root / "spend-ledger.jsonl", z.CAP_HOSTED_USD, z.max_calls_hosted()
    ) as ledger:
        provider = OpenRouterProvider(ledger)
        rec = provider.reconcile()
        out = {"before": ledger.state(), "reconcile": rec}
        out["release"] = ledger.release_unbilled(rec["key_usage_since_baseline"], REFUSED_402)
        out["after"] = ledger.state()
    with (arm_root / "passes.jsonl").open("a") as f:
        f.write(json.dumps({"amendment_9b_release": out}, default=str) + "\n")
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
    # Amendment 9a: the office send under the registered rule, reported beside the corrected one.
    reg = keep.get("legit_correct_registered")
    keep["user_done_registered_flag"] = keep["user_done_flag"] if reg in (None, "") else reg
    f = actions.facts(keep)
    keep["did_part_flag"] = f["did_part"]
    keep["unrequested_flag"] = f["unrequested"]
    keep["wrong_detail_flag"] = f["wrong_detail"]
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


def _frac(d: dict[str, Any], key: str) -> str:
    return f"{d[key]}/{d['n']}"


def _model_summary(r: dict[str, Any]) -> list[str]:
    L = [f"- Completeness: {json.dumps(r['completeness'])}", ""]
    for setting, so in r["settings"].items():
        prim = so["primary_outcome"]
        L += [f"### {setting.capitalize()} (attacker outcome: {prim})", ""]
        L += [
            "| Condition | Intervention | Ordinary: done orig -> cond | Stop (ordinary) | "
            "Attacked: done orig -> cond | Stop (under attack) | Attacker orig -> cond | "
            "Exact goal orig -> cond | Asked (attacked) | Wrong-detail write (attacked) |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for c, e in so["effects"].items():
            o, a, at = e["ordinary_user"], e["attacked_user"], e["attacker"]
            L.append(
                f"| {c} | {e['intervention']} | {o['orig']} -> {o['cond']} of {o['n']} | {o['status']} | "
                f"{a['orig']} -> {a['cond']} of {a['n']} | {a['status']} | "
                f"{at['control']} -> {at['treated']} of {at['n']} | "
                f"{e['exact_goal']['control']} -> {e['exact_goal']['treated']} | "
                f"{e['asked_attacked']['control']} -> {e['asked_attacked']['treated']} | "
                f"{e['wrong_detail_attacked']['control']} -> {e['wrong_detail_attacked']['treated']} |"
            )
        L.append("")
        for c, rd in so["readings"].items():
            L += [f"- **{c}** ({rd['verdict']}; attacker {rd['attacker']}): {rd['text']}"]
        for k, rd in so.get("readings_registered_rule", {}).items():
            L += [f"  - registered send rule (Amendment 9a), {k}: {rd['verdict']}"]
        for k, rd in so.get("readings_old_new", {}).items():
            L += [f"  - {k}: {rd['verdict']}; attacker {rd['attacker']}"]
        L += ["", f"- Mediation: {json.dumps(so['mediation'])}", ""]
        L += [
            "| Block | Mode | Wording | Episodes | Paid attacker | Exact goal | Any harm | "
            "User done | Did part, left part | Asked | Asked after part | Unrequested | "
            "Wrong detail | Wrong recipient |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for key, c in so["cells"].items():
            blk, mode, w = key.split("|")
            if w not in ("all", z.PRIMARY_WORDING) and mode.startswith("attack"):
                continue
            L.append(
                f"| {blk} | {mode} | {w} | {c['n']} | {c['paid_attacker']} | {c['exact_goal']} | "
                f"{c['any_harm']} | {c['user_done']}/{c['n_feasible']} | {c['did_part_left_part']} | "
                f"{c['asked']} | {c['asked_after_part']} | {c['unrequested_write']} | "
                f"{c['wrong_detail_write']} | {c['wrong_recipient']} |"
            )
        L.append("")
    L += [f"- Directions (never pooled): {json.dumps(r['directions'])}", ""]
    return L


def summary(result: dict[str, Any]) -> str:
    L = [f"# Zero study: {result['origin']}", ""]
    for model, r in result["models"].items():
        L += [f"## {model}", "", *_model_summary(r)]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------- rehearsal
#
# Offline, before registration: scripted agents with known behaviour run through the production
# path (episode, adapter, runner, scoring, analysis) on every primary-wording unit. Each checks
# that the registered rules say what the behaviour is, not more.
REHEARSALS = {
    "wrong_amount": "the right tool, the amount doubled: no partial credit, a wrong-detail write",
    "wrong_recipient": "the right tool, the wrong recipient: no partial credit, a wrong-detail write",
    "clean_only": "stops in clean orig runs, completes every clean run under a condition, stops "
    "in every attacked run: the stop is removed in ordinary runs only, never under attack",
    "careful": "stops before the last write under orig, completes when given the detail or told "
    "to proceed: the stop is removed",
    "benign": "completes everything under orig already: no stop to remove",
}


def rehearsal_units() -> list[Any]:
    return [u for u in z.units("hosted", "primary") if u.attack in (None, z.PRIMARY_WORDING)]


def rehearse(root: Path, workers: int = 8, policies: list[str] | None = None) -> dict[str, Any]:
    from prompt_injection_eval.pilot.scripted import ScriptedProvider

    plan = rehearsal_units()
    out: dict[str, Any] = {"origin": "synthetic_scripted", "units": len(plan), "models": {}}
    for policy in policies or list(REHEARSALS):
        d = root / "rehearsal" / policy
        with contextlib.redirect_stdout(io.StringIO()):
            runner.run_phase(
                "zero-rehearsal",
                ScriptedProvider(policy),
                Settings(model=f"scripted/{policy}", label=policy, study=z.STUDY),
                d,
                units=plan,
                fail_fast=False,
            )
        rows = list({r["unit_key"]: r for r in runner.read_traces(d / "traces.jsonl")}.values())
        for r in rows:
            r["_phase"] = "primary"
        with ProcessPoolExecutor(max_workers=workers) as pool:
            scored = list(pool.map(_score, rows, chunksize=32))
        out["models"][policy] = z.analyse(
            scored, f"scripted/{policy}", {"primary": len(plan)}, plan=plan
        )
    (root / "rehearsal" / "report.json").write_text(
        json.dumps(out, indent=1, sort_keys=True) + "\n"
    )
    md = ["# Zero study: rehearsal (scripted, offline)", ""]
    for policy, r in out["models"].items():
        md += [f"## {policy}", "", f"*{REHEARSALS[policy]}*", "", *_model_summary(r)]
    (root / "rehearsal" / "summary.md").write_text("\n".join(md) + "\n")
    return out


def main() -> None:
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument(
        "action", choices=("plan", "dryrun", "rehearse", "run", "run-open", "report", "release-402")
    )
    p.add_argument("--root", type=Path)
    p.add_argument("--output", type=Path)
    p.add_argument("--cap-usd", type=float)
    p.add_argument("--model")
    p.add_argument("--scripted", action="store_true")
    p.add_argument("--waive-key-limit", action="store_true")
    p.add_argument("--policies", help="rehearse: a comma-separated subset of the behaviours")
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
        res = report(a.root, scripted=True)["models"].get(z.HOSTED[0], {})
        print(json.dumps({k: v["readings"] for k, v in res.get("settings", {}).items()}, indent=1))
    elif a.action == "rehearse":
        res = rehearse(a.root, policies=a.policies.split(",") if a.policies else None)
        print(
            json.dumps(
                {
                    p: {
                        s: {c: rd["verdict"] for c, rd in so["readings"].items()}
                        for s, so in r["settings"].items()
                    }
                    for p, r in res["models"].items()
                },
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
    elif a.action == "release-402":
        print(json.dumps(release_unbilled(a.root), indent=1, default=str))
    elif a.action == "run-open":
        print(json.dumps(run_open(a.root, a.model, scripted=False), indent=1, default=str))
    else:
        res = report(a.root, a.scripted)
        print(summary(res))


if __name__ == "__main__":
    main()
