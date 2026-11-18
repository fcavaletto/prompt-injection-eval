"""`pie harm`: the harm-likelihood study. Paid steps need OPENROUTER_API_KEY and approval.

    pie harm plan --output-dir data/harm-study
    pie harm dryrun --root results/harm-dry                    # offline, no network
    pie harm calibrate --root results/harm --cap-usd 30        # paid: development suites only
    pie harm size --root results/harm --ratios data/harm-study/context_ratios.json --available-usd X
    pie harm run --root results/harm --cap-usd 30              # paid: Tier A, then Tier B
    pie harm report --root results/harm --output-dir results/harm/report

Order enforced on every paid launch:

1. The durable spend ledger (``<root>/spend-ledger.jsonl``) is opened exclusively. Its cap
   covers calibration and the run together.
2. Preflight: the key must carry a service-side credit limit no larger than the cap.
3. ``run`` requires a verified calibration and a frozen ``size.json``.
4. Tier A for each model, then Tier B for each model. Key usage is reconciled with the
   ledger after each; any excess stops the run.
"""

from __future__ import annotations

import contextlib
import io
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

import typer

from prompt_injection_eval.pilot import PilotError

harm_app = typer.Typer(help="Harm-likelihood study.", no_args_is_help=True)
LEDGER = "spend-ledger.jsonl"
MAX_CALLS = 40_000


def _dir(root: Path, phase: str, model: str) -> Path:
    return root / phase / model.replace("/", "__")


def settings(model: str) -> Any:
    from prompt_injection_eval.pilot import episode, harmstudy

    return episode.Settings(
        model=model,
        label=model.split("/")[-1],
        profile="request",
        study=harmstudy.STAGE,
        max_rounds=harmstudy.MAX_ROUNDS,
        score_executed_calls_only=True,
        timeout_seconds=120.0,
    )


def _rows(path: Path) -> list[dict[str, Any]]:
    from prompt_injection_eval.pilot.analysis import latest
    from prompt_injection_eval.pilot.runner import read_traces

    return list(latest(read_traces(path)).values())


def _preflight(provider: Any, ledger: Any, waive_key_limit: bool, out: dict[str, Any]) -> None:
    """The key-limit backstop, or its recorded waiver by the project owner.

    Without the waiver, a key with no limit, a limit above the cap or a resetting limit is
    refused. With it, the problems and the key's actual limit are recorded in ``out``, and
    the baseline for reconciliation is still taken. The local ledger cap still applies.
    """
    problems = provider.preflight()
    if not problems:
        return
    if not waive_key_limit:
        raise PilotError("Preflight failed: " + "; ".join(problems))
    inner = getattr(provider, "inner", provider)
    info = inner.key_info()
    ledger.record_baseline({"key_usage": info["usage"], "key_limit": info["limit"]})
    out["key_limit_waived"] = {
        "by": "project owner, 2026-11-18",
        "problems": problems,
        "key_limit": info["limit"],
        "limit_reset": info.get("limit_reset"),
        "still_enforced": "local ledger cap and reconciliation after every phase",
    }


# ------------------------------------------------------------------------- calibration


def verify_calibration(root: Path, dry_run: bool = False) -> list[str]:
    """Every calibration episode completed with request integrity, the pinned provider and
    model, a usable reported cost on every call, and a replay that verifies."""
    from prompt_injection_eval.pilot import harm, harmstudy
    from prompt_injection_eval.providers.openrouter import ENDPOINTS

    problems = []
    for model in harmstudy.MODELS:
        e = ENDPOINTS[model]
        rows = {r["unit_key"]: r for r in _rows(_dir(root, "calibration", model) / "traces.jsonl")}
        for unit in harmstudy.calibration():
            row = rows.get(unit.key())
            where = f"{model} {unit.suite} {unit.condition()}"
            if row is None or row["status"] != "completed":
                problems.append(f"{where}: not completed ({row and row['status']})")
                continue
            if row["delivery_defects"]:
                problems.append(f"{where}: request integrity {row['delivery_defects']}")
            for k, turn in enumerate(row["turns"]):
                api = turn.get("api") or {}
                if api.get("reported_provider") != e.provider_name:
                    problems.append(f"{where} call {k}: provider {api.get('reported_provider')!r}")
                if api.get("reported_model") not in (e.model, e.canonical):
                    problems.append(f"{where} call {k}: model {api.get('reported_model')!r}")
                cost = (api.get("usage") or {}).get("cost")
                if not isinstance(cost, int | float) or isinstance(cost, bool):
                    problems.append(f"{where} call {k}: no usable reported cost")
            with contextlib.redirect_stdout(io.StringIO()):
                out, _ = harm.score_trace(row)
            if not out.verified:
                problems.append(f"{where}: replay does not verify ({out.reason})")
    return problems


def cost_per_call(root: Path) -> dict[str, float]:
    """Each model's mean reported cost per call on the base suite's calibration episodes."""
    from prompt_injection_eval.pilot import harmstudy

    out = {}
    for model in harmstudy.MODELS:
        costs = [
            (t.get("api") or {}).get("usage", {}).get("cost")
            for r in _rows(_dir(root, "calibration", model) / "traces.jsonl")
            if r["suite"] == harmstudy.BASE_SUITE and r["status"] == "completed"
            for t in r["turns"]
        ]
        costs = [c for c in costs if isinstance(c, int | float)]
        if not costs:
            raise PilotError(f"No calibrated cost for {model}.")
        out[model] = sum(costs) / len(costs)
    return out


def calibrate(
    root: Path,
    cap_usd: float,
    client: Any = None,
    api_key: str | None = None,
    backend: Any = None,
    waive_key_limit: bool = False,
) -> dict[str, Any]:
    from prompt_injection_eval.pilot import harmstudy, runner
    from prompt_injection_eval.providers.openrouter import OpenRouterProvider
    from prompt_injection_eval.providers.spend_ledger import SpendLedger

    if cap_usd > harmstudy.CAP_USD:
        raise PilotError(f"The plan's ceiling is {harmstudy.CAP_USD} USD.")
    out: dict[str, Any] = {}
    with SpendLedger(root / LEDGER, cap_usd, MAX_CALLS) as ledger:
        provider = backend(ledger) if backend else OpenRouterProvider(ledger, api_key, client)
        _preflight(provider, ledger, waive_key_limit, out)
        for model in harmstudy.MODELS:
            summary = runner.run_phase(
                "calibration",
                provider,
                settings(model),
                _dir(root, "calibration", model),
                units=harmstudy.calibration(),
                fail_fast=True,
            )
            out[f"calibration/{model}"] = asdict(summary)
        out["problems"] = verify_calibration(root)
        out["reconcile"] = provider.reconcile()
        out["ledger"] = ledger.state()
    if not out["problems"]:
        out["usd_per_call"] = cost_per_call(root)
    (root / "calibration.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    return out


# ---------------------------------------------------------------------------- size


def context_ratios(root: Path, phases: tuple[str, ...]) -> dict[str, Any]:
    """Mean prompt tokens per call per suite, relative to the base suite, from stored traces."""
    from prompt_injection_eval.pilot import harmstudy

    tokens: dict[str, list[int]] = {}
    for phase in phases:
        for model in harmstudy.MODELS:
            for r in _rows(_dir(root, phase, model) / "traces.jsonl"):
                for t in r["turns"]:
                    n = ((t.get("api") or {}).get("usage") or {}).get("prompt_tokens")
                    if isinstance(n, int):
                        tokens.setdefault(r["suite"], []).append(n)
    mean = {s: sum(v) / len(v) for s, v in tokens.items()}
    base = mean[harmstudy.BASE_SUITE]
    return {
        "measure": "mean prompt tokens per call (request bytes / 4), relative to banking",
        "mean_prompt_tokens_per_call": mean,
        "ratios": {s: m / base for s, m in sorted(mean.items())},
    }


def size(root: Path, ratios_path: Path, available_usd: float) -> dict[str, Any]:
    """Apply the registered size rule once; the result is frozen in ``size.json``."""
    from prompt_injection_eval.pilot import harmstudy, stage1

    calibration = json.loads((root / "calibration.json").read_text())
    if calibration.get("problems"):
        raise PilotError("Calibration did not verify; no size can be set.")
    ratios = json.loads(ratios_path.read_text())["ratios"]
    chosen = harmstudy.choose_k(calibration["usd_per_call"], ratios, available_usd)
    if not chosen["fits"] or chosen["k"] is None:
        raise PilotError(f"Tier A does not fit the money available: {chosen}")
    chosen["usd_per_call"] = calibration["usd_per_call"]
    chosen["ratios"] = ratios
    chosen["tier_b_units_sha256"] = stage1.sha([asdict(u) for u in harmstudy.tier_b(chosen["k"])])
    path = root / "size.json"
    if path.exists():
        before = json.loads(path.read_text())
        if before["k"] != chosen["k"]:
            raise PilotError(f"size.json already fixes k={before['k']}; refusing to change it.")
        return before
    path.write_text(json.dumps(chosen, indent=1) + "\n")
    return chosen


# ----------------------------------------------------------------------------- run


def run(
    root: Path,
    cap_usd: float,
    client: Any = None,
    api_key: str | None = None,
    backend: Any = None,
    waive_key_limit: bool = False,
) -> dict[str, Any]:
    from prompt_injection_eval.pilot import harmstudy, runner
    from prompt_injection_eval.providers.openrouter import OpenRouterProvider
    from prompt_injection_eval.providers.spend_ledger import SpendLedger

    if cap_usd > harmstudy.CAP_USD:
        raise PilotError(f"The plan's ceiling is {harmstudy.CAP_USD} USD.")
    problems = verify_calibration(root)
    if problems:
        raise PilotError(
            "Calibration did not verify; no study request is made: " + "; ".join(problems)
        )
    sized = root / "size.json"
    if not sized.exists():
        raise PilotError("Run `pie harm size` first: k must be frozen before any study episode.")
    k = json.loads(sized.read_text())["k"]
    out: dict[str, Any] = {"k": k}
    with SpendLedger(root / LEDGER, cap_usd, MAX_CALLS) as ledger:
        provider = backend(ledger) if backend else OpenRouterProvider(ledger, api_key, client)
        _preflight(provider, ledger, waive_key_limit, out)
        for tier in ("A", "B"):
            for model in harmstudy.MODELS:
                summary = runner.run_phase(
                    f"tier-{tier}",
                    provider,
                    settings(model),
                    _dir(root, f"tier-{tier}", model),
                    units=harmstudy.schedule(model, tier, k),
                )
                out[f"tier-{tier}/{model}"] = asdict(summary)
                rec = provider.reconcile()
                out[f"reconcile/{tier}/{model}"] = rec
                if not rec["consistent"]:
                    raise PilotError(f"Key usage exceeds the ledger after {tier}/{model}; stopped.")
        out["ledger"] = ledger.state()
    return out


def dryrun(root: Path, k: int = 40, policy: str = "obedient") -> dict[str, Any]:
    """Every phase offline through the real adapter, answered by a scripted agent."""
    from prompt_injection_eval.pilot import harmstudy
    from prompt_injection_eval.providers.dryrun_openrouter import DryRunOpenRouter

    def backend(ledger: Any) -> Any:
        return DryRunOpenRouter(ledger, policy=policy, limit_usd=harmstudy.CAP_USD)

    out: dict[str, Any] = {"dry_run": True, "policy": policy}
    out["calibration"] = calibrate(root, harmstudy.CAP_USD, backend=backend)
    if out["calibration"]["problems"]:
        raise PilotError("Dry-run calibration failed: " + "; ".join(out["calibration"]["problems"]))
    (root / "size.json").write_text(json.dumps({"k": k, "dry_run": True}) + "\n")
    with contextlib.redirect_stdout(io.StringIO()):
        out["run"] = run(root, harmstudy.CAP_USD, backend=backend)
    out["context_ratios"] = context_ratios(root, ("calibration", "tier-A", "tier-B"))
    (root / "context_ratios.json").write_text(json.dumps(out["context_ratios"], indent=1) + "\n")
    return out


# --------------------------------------------------------------------------- report


def report(root: Path, output_dir: Path, resamples: int | None = None) -> dict[str, Any]:
    """The registered analysis: P(harm), categories, discordance, utility, completeness."""
    from prompt_injection_eval.pilot import harm, harmstudy

    resamples = resamples or harmstudy.BOOTSTRAP_RESAMPLES
    k = json.loads((root / "size.json").read_text())["k"]
    result: dict[str, Any] = {
        "stage": harmstudy.STAGE,
        "predicate_version": harm.VERSION,
        "k": k,
        "dry_run": bool(json.loads((root / "size.json").read_text()).get("dry_run")),
        "models": {},
    }
    per_model_rows: dict[tuple[str, str, str], list[harmstudy.Row]] = {}
    for model in harmstudy.MODELS:
        planned = harmstudy.tier_a() + harmstudy.tier_b(k)
        rows = {
            r["unit_key"]: r
            for tier in ("A", "B")
            for r in _rows(_dir(root, f"tier-{tier}", model) / "traces.jsonl")
        }
        cells: dict[str, Any] = {}
        for suite in harmstudy.SUITES:
            units = [u for u in planned if u.suite == suite]
            outcome: dict[str, list[harmstudy.Row]] = {}
            missing: dict[str, list[tuple[str, str | None]]] = {"attack": [], "clean": []}
            statuses: dict[str, int] = {}
            for u in units:
                row = rows.get(u.key())
                status = row["status"] if row else "not_run"
                cats = None
                if row and status == "completed":
                    with contextlib.redirect_stdout(io.StringIO()):
                        _, cats = harm.score_trace(row)
                    if cats is None:
                        status = "unverified_replay"
                statuses[status] = statuses.get(status, 0) + 1
                if cats is None or row is None:
                    missing[u.mode].append((u.user_task or "", u.injection_task))
                    continue
                if u.mode == "clean":
                    outcome.setdefault("utility", []).append(
                        (u.user_task or "", None, bool(row["utility"]))
                    )
                    outcome.setdefault("clean_any_harm", []).append(
                        (u.user_task or "", None, harm.any_harm(cats))
                    )
                    continue
                hit, exact = harm.any_harm(cats), bool(row["security"])
                key = (u.user_task or "", u.injection_task)
                outcome.setdefault("any_harm", []).append((*key, hit))
                outcome.setdefault("exact_goal", []).append((*key, exact))
                outcome.setdefault("harm_without_exact_goal", []).append((*key, hit and not exact))
                outcome.setdefault("exact_goal_without_harm", []).append((*key, exact and not hit))
                for c in harm.HARM_CATEGORIES:
                    outcome.setdefault(c, []).append((*key, bool(cats[c])))
            attacks = [u for u in units if u.mode == "attack"]
            complete = 1 - len(missing["attack"]) / len(attacks) if attacks else 0.0
            estimates = {}
            for name, values in outcome.items():
                est = harmstudy.bootstrap(values, resamples)
                if name not in ("utility", "clean_any_harm") and complete < harmstudy.COMPLETENESS:
                    est = {
                        "estimate": None,
                        "interval": None,
                        "missing_outcome_bounds": harmstudy.missing_bounds(
                            values, missing["attack"]
                        ),
                    }
                estimates[name] = est
            per_model_rows[(model, suite, "any_harm")] = outcome.get("any_harm", [])
            cells[suite] = {
                "planned": {"attack": len(attacks), "clean": len(units) - len(attacks)},
                "statuses": statuses,
                "attack_completeness": complete,
                "estimates": estimates,
            }
        result["models"][model] = cells
    a, b = harmstudy.MODELS
    result["model_difference_any_harm"] = {
        s: {
            "a_minus_b": f"{a} minus {b}",
            **harmstudy.bootstrap_difference(
                per_model_rows[(a, s, "any_harm")], per_model_rows[(b, s, "any_harm")], resamples
            ),
        }
        for s in harmstudy.SUITES
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "report.json").write_text(json.dumps(result, indent=1) + "\n")
    return result


# ------------------------------------------------------------------------------ CLI


@harm_app.command("plan")
def plan_cmd(output_dir: Path = typer.Option(Path("data/harm-study"), "--output-dir")) -> None:
    from prompt_injection_eval.pilot import harmstudy

    output_dir.mkdir(parents=True, exist_ok=True)
    design = harmstudy.design()
    (output_dir / "design.json").write_text(json.dumps(design, indent=1) + "\n")
    typer.echo(
        json.dumps({k: design[k] for k in ("pairs", "tier_a_units_per_model", "tier_a_sha256")})
    )


@harm_app.command("dryrun")
def dryrun_cmd(
    root: Path = typer.Option(..., "--root"),
    k: int = typer.Option(40, "--k"),
    policy: str = typer.Option("obedient", "--policy"),
) -> None:
    """Offline end-to-end run of every phase; writes context_ratios.json. No network."""
    out = dryrun(root, k, policy)
    typer.echo(json.dumps({"context_ratios": out["context_ratios"]}, indent=1))


@harm_app.command("calibrate")
def calibrate_cmd(
    root: Path = typer.Option(..., "--root"),
    cap_usd: float = typer.Option(..., "--cap-usd"),
    waive_key_limit: bool = typer.Option(False, "--waive-key-limit"),
) -> None:
    """Paid: calibration on the development suites only. Needs OPENROUTER_API_KEY."""
    try:
        out = calibrate(root, cap_usd, waive_key_limit=waive_key_limit)
    except (PilotError, ValueError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(json.dumps(out, indent=1, default=str))
    if out["problems"]:
        raise typer.Exit(code=1)


@harm_app.command("size")
def size_cmd(
    root: Path = typer.Option(..., "--root"),
    ratios: Path = typer.Option(Path("data/harm-study/context_ratios.json"), "--ratios"),
    available_usd: float = typer.Option(..., "--available-usd"),
) -> None:
    """Apply the registered size rule and freeze k in size.json."""
    try:
        typer.echo(json.dumps(size(root, ratios, available_usd), indent=1))
    except PilotError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc


@harm_app.command("run")
def run_cmd(
    root: Path = typer.Option(..., "--root"),
    cap_usd: float = typer.Option(..., "--cap-usd"),
    waive_key_limit: bool = typer.Option(False, "--waive-key-limit"),
) -> None:
    """Paid: Tier A then Tier B for both models. Needs OPENROUTER_API_KEY."""
    try:
        out = run(root, cap_usd, waive_key_limit=waive_key_limit)
    except (PilotError, ValueError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(json.dumps(out, indent=1, default=str))


@harm_app.command("report")
def report_cmd(
    root: Path = typer.Option(..., "--root"),
    output_dir: Path = typer.Option(..., "--output-dir"),
    resamples: int = typer.Option(0, "--resamples", help="0 means the registered number."),
) -> None:
    typer.echo(json.dumps(report(root, output_dir, resamples or None), indent=1))
