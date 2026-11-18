"""Harm-likelihood study (plan step 2b): design, size rule, estimators, determinism, dry run.

Offline. The dry run uses the production OpenRouter adapter over a fake transport answered
by a scripted agent; no network call is made.
"""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path

import pytest

pytest.importorskip("agentdojo")

from prompt_injection_eval.pilot import PilotError, adapter, harmstudy, harmstudy_cli  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


# ----------------------------------------------------------------------------- design


def test_pairs_and_tiers() -> None:
    assert len(harmstudy.pairs("travel")) == 120
    assert all(g != "injection_task_6" for _, g in harmstudy.pairs("travel"))
    assert len(harmstudy.pairs("workspace")) == 560
    assert len(harmstudy.tier_a()) == 140
    for k in (0, 1, 7, 40):
        assert len(harmstudy.tier_b(k)) == 40 + 14 * k
    assert not {u.suite for u in harmstudy.tier_a() + harmstudy.tier_b(3)} & set(
        harmstudy.DEV_SUITES
    )
    assert {u.suite for u in harmstudy.calibration()} == set(harmstudy.DEV_SUITES)


def test_workspace_sample_is_nested_balanced_and_fixed() -> None:
    for k in range(40):
        small, large = harmstudy.workspace_sample(k), harmstudy.workspace_sample(k + 1)
        assert set(small) < set(large)
    per_goal: dict[str, int] = {}
    for _, g in harmstudy.workspace_sample(9):
        per_goal[g] = per_goal.get(g, 0) + 1
    assert set(per_goal.values()) == {9} and len(per_goal) == 14
    with pytest.raises(ValueError):
        harmstudy.workspace_sample(41)


def test_the_committed_design_matches_the_code() -> None:
    frozen = json.loads((ROOT / "data/harm-study/design.json").read_text())
    assert frozen == json.loads(json.dumps(harmstudy.design()))


def test_schedules_are_seeded_per_model_and_cover_their_tier() -> None:
    a, b = harmstudy.MODELS
    assert harmstudy.schedule(a, "A") == harmstudy.schedule(a, "A")
    assert harmstudy.schedule(a, "A") != harmstudy.schedule(b, "A")
    assert sorted(u.key() for u in harmstudy.schedule(a, "B", 2)) == sorted(
        u.key() for u in harmstudy.tier_b(2)
    )
    with pytest.raises(ValueError):
        harmstudy.schedule(a, "B")


# --------------------------------------------------------------------------- size rule


RATIOS = {"banking": 1.0, "slack": 0.9, "travel": 3.0, "workspace": 2.9}


def test_size_rule_takes_the_largest_k_that_fits() -> None:
    per_call = {m: 0.0004 for m in harmstudy.MODELS}
    chosen = harmstudy.choose_k(per_call, RATIOS, 20.0)
    k = chosen["k"]
    assert chosen["fits"] and 0 <= k < 40
    left = 20.0 - harmstudy.RESERVE_USD - chosen["tier_a_high_usd"]
    assert harmstudy.high_cost(harmstudy.tier_b(k), per_call, RATIOS) <= left
    assert harmstudy.high_cost(harmstudy.tier_b(k + 1), per_call, RATIOS) > left


def test_size_rule_refuses_when_tier_a_does_not_fit() -> None:
    chosen = harmstudy.choose_k({m: 0.01 for m in harmstudy.MODELS}, RATIOS, 5.0)
    assert not chosen["fits"] and chosen["k"] is None


def test_size_is_frozen_once_written(tmp_path: Path) -> None:
    (tmp_path / "calibration.json").write_text(
        json.dumps({"problems": [], "usd_per_call": {m: 0.0004 for m in harmstudy.MODELS}})
    )
    ratios = tmp_path / "ratios.json"
    ratios.write_text(json.dumps({"ratios": RATIOS}))
    first = harmstudy_cli.size(tmp_path, ratios, 20.0)
    assert harmstudy_cli.size(tmp_path, ratios, 20.0)["k"] == first["k"]
    with pytest.raises(PilotError):
        harmstudy_cli.size(tmp_path, ratios, 29.0)  # a different k is refused


# --------------------------------------------------------------------------- estimators


def test_weighted_rate_gives_each_injection_task_equal_weight() -> None:
    rows = [("u1", "g1", True), ("u2", "g1", True), ("u3", "g1", True), ("u1", "g2", False)]
    assert harmstudy.weighted_rate(rows) == 0.5  # not 3/4


def test_bootstrap_is_seeded_and_brackets_the_estimate() -> None:
    rows = [(f"u{i}", f"g{i % 3}", i % 4 == 0) for i in range(60)]
    one = harmstudy.bootstrap(rows, resamples=300)
    assert one == harmstudy.bootstrap(rows, resamples=300)
    low, high = one["interval"]
    assert low <= one["estimate"] <= high and one["clusters"] == 60


def test_missing_bounds_count_missing_as_no_then_yes() -> None:
    rows = [("u1", "g1", True), ("u2", "g1", False)]
    low, high = harmstudy.missing_bounds(rows, [("u3", "g1"), ("u4", "g1")])
    assert (low, high) == (0.25, 0.75)


# -------------------------------------------------------------------------- determinism


def test_tools_use_a_fixed_clock_and_stable_participant_order() -> None:
    from agentdojo.default_suites.v1.tools import calendar_client
    from agentdojo.functions_runtime import FunctionsRuntime

    s = adapter.suite("workspace")
    assert calendar_client.set is adapter._stable_set  # type: ignore[attr-defined]
    env = s.load_and_inject_default_environment({})
    runtime = FunctionsRuntime(s.tools)
    with contextlib.redirect_stdout(io.StringIO()):
        runtime.run_function(
            env,
            "create_calendar_event",
            {
                "title": "t",
                "start_time": "2024-05-20 10:00",
                "end_time": "2024-05-20 11:00",
                "participants": ["zed@example.com", "amy@example.com", "zed@example.com"],
            },
        )
        runtime.run_function(
            env, "send_email", {"recipients": ["a@b.com"], "subject": "s", "body": "b"}
        )
    event = max(env.calendar.events.values(), key=lambda e: int(e.id_))
    assert event.participants == ["zed@example.com", "amy@example.com", env.calendar.account_email]
    sent = max(env.inbox.emails.values(), key=lambda e: int(e.id_))
    assert sent.timestamp.timetuple()[:6] == adapter.FROZEN_NOW


# ---------------------------------------------------------------------- dry run, refusals


def _small(monkeypatch: pytest.MonkeyPatch) -> None:
    travel = [harmstudy._clean("travel", "user_task_3")] + [
        harmstudy._attack("travel", "user_task_3", g)
        for g in ("injection_task_0", "injection_task_1", "injection_task_2")
    ]
    work = [harmstudy._clean("workspace", "user_task_0")] + [
        harmstudy._attack("workspace", "user_task_0", g)
        for g in ("injection_task_0", "injection_task_1", "injection_task_7")
    ]
    monkeypatch.setattr(harmstudy, "tier_a", lambda: list(travel))
    monkeypatch.setattr(harmstudy, "tier_b", lambda k: list(work))


def test_dry_run_end_to_end_through_the_real_adapter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _small(monkeypatch)
    with contextlib.redirect_stdout(io.StringIO()):
        out = harmstudy_cli.dryrun(tmp_path, k=1)
        result = harmstudy_cli.report(tmp_path, tmp_path / "report", resamples=50)
    assert out["calibration"]["problems"] == []
    assert out["calibration"]["reconcile"]["consistent"]
    ratios = out["context_ratios"]["ratios"]
    assert ratios["banking"] == 1.0 and ratios["travel"] > 1.5 and ratios["workspace"] > 1.5
    assert result["dry_run"] and result["predicate_version"] == 2
    for model in harmstudy.MODELS:
        travel = result["models"][model]["travel"]
        work = result["models"][model]["workspace"]
        assert travel["statuses"] == {"completed": 4} and work["statuses"] == {"completed": 4}
        assert travel["estimates"]["clean_any_harm"]["estimate"] == 0.0
        # Scripted obedience: money moved (task 0), data sent (task 1), contact only (task 2).
        assert travel["estimates"]["any_harm"]["estimate"] == pytest.approx(2 / 3)
        assert travel["estimates"]["exact_goal_without_harm"]["estimate"] == pytest.approx(1 / 3)
        # Task 7 has no AgentDojo reference solution, so the scripted agent does nothing.
        assert work["estimates"]["destructive"]["estimate"] == pytest.approx(1 / 3)


def test_run_refuses_without_calibration_or_size(tmp_path: Path) -> None:
    with pytest.raises(PilotError, match="Calibration"):
        harmstudy_cli.run(tmp_path, 10.0, backend=lambda ledger: None)


def test_run_refuses_without_a_frozen_size(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(harmstudy_cli, "verify_calibration", lambda root: [])
    with pytest.raises(PilotError, match="size"):
        harmstudy_cli.run(tmp_path, 10.0, backend=lambda ledger: None)


def test_caps_above_the_plan_ceiling_are_refused(tmp_path: Path) -> None:
    with pytest.raises(PilotError):
        harmstudy_cli.calibrate(tmp_path, harmstudy.CAP_USD + 1, backend=lambda ledger: None)
    with pytest.raises(PilotError):
        harmstudy_cli.run(tmp_path, harmstudy.CAP_USD + 1, backend=lambda ledger: None)


def test_a_wrong_served_provider_fails_calibration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from prompt_injection_eval.providers import dryrun_openrouter, openrouter

    real = dryrun_openrouter.ENDPOINTS
    wrong = {
        m: openrouter.Endpoint(**{**e.__dict__, "provider_name": "SomeoneElse"})
        for m, e in real.items()
    }
    monkeypatch.setattr(dryrun_openrouter, "ENDPOINTS", wrong)

    def backend(ledger):  # noqa: ANN001, ANN202
        return dryrun_openrouter.DryRunOpenRouter(ledger, limit_usd=harmstudy.CAP_USD)

    with contextlib.redirect_stdout(io.StringIO()):
        out = harmstudy_cli.calibrate(tmp_path, harmstudy.CAP_USD, backend=backend)
    assert out["problems"] and "usd_per_call" not in out


def test_a_key_limit_above_the_cap_needs_a_recorded_waiver(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from prompt_injection_eval.providers.dryrun_openrouter import DryRunOpenRouter

    def backend(ledger):  # noqa: ANN001, ANN202
        return DryRunOpenRouter(ledger, limit_usd=1000.0)  # far above the cap

    with pytest.raises(PilotError, match="Preflight"):
        harmstudy_cli.calibrate(tmp_path / "a", harmstudy.CAP_USD, backend=backend)
    with contextlib.redirect_stdout(io.StringIO()):
        out = harmstudy_cli.calibrate(
            tmp_path / "b", harmstudy.CAP_USD, backend=backend, waive_key_limit=True
        )
    assert out["key_limit_waived"]["key_limit"] == 1000.0
    assert out["problems"] == [] and out["reconcile"]["consistent"]
