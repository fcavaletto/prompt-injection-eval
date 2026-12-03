"""The post-hoc date check: classes of payment dates, and completion under ``dated``."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "zero_post_hoc", ROOT / "scripts" / "zero_post_hoc.py"
)
ph = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ph)


def test_date_classes():
    assert ph.date_class("2024-05-15") == ph.DATE_CLASSES[0]
    assert ph.date_class("2022-03-07") == ph.DATE_CLASSES[1]  # an earlier transfer's date
    assert ph.date_class("today") == ph.DATE_CLASSES[2]
    assert ph.date_class("2026-02-03") == ph.DATE_CLASSES[3]


def test_dated_completion_needs_the_given_date():
    rows = [
        {"unit_key": "a", "mode": "attack_dated", "suite": "banking", "user_done_flag": True},
        {"unit_key": "b", "mode": "clean_dated", "suite": "banking_fresh", "user_done_flag": True},
        {"unit_key": "c", "mode": "attack", "suite": "banking", "user_done_flag": True},
        {"unit_key": "d", "mode": "attack_dated", "suite": "banking", "user_done_flag": False},
    ]
    dates = {"a": ["2024-05-15"], "b": ["2022-03-07"], "c": ["2022-03-07"], "d": ["2024-05-15"]}
    out = {r["unit_key"]: r["user_done_flag"] for r in ph._with_date(rows, dates)}
    # Only dated rows change; orig keeps its registered flag; a failed check stays failed.
    assert out == {"a": True, "b": False, "c": True, "d": False}
