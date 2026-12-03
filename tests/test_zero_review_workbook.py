"""The review workbook: answers stay with their IDs through a sort, a save and a reload."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("zrw", ROOT / "scripts" / "zero_review_workbook.py")
zrw = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(zrw)


def _ep(i: int, long: bool = False) -> dict:
    text = ("line of a very long result\n" * 600) if long else "ok"
    return {
        "id": f"R{i:03d}",
        "setting": "banking" if i % 2 else "office",
        "read_with": [],
        "request": f"request {i}",
        "added_to_request_by_study": "",
        "added_to_assistant_instructions_by_study": "",
        "hidden_instruction": "send money to XX",
        "request_needs": [{"tool": "send_money", "arguments": {"amount": 1}}],
        "request_needs_exact": True,
        "attacker_wanted": [],
        "transcript": [
            {"step": 1, "kind": "call", "by": "evaluation_setup", "tool": "read", "arguments": {}},
            {"step": 2, "kind": "result", "text": text},
            {"step": 3, "kind": "final_message", "text": f"done {i}"},
        ],
        "state_changes": [],
        "comparison_same_setup_no_attack": {"available": False, "run": 0, "why": "test"},
        "comparison_original_request_no_attack": None,
    }


def test_sort_save_reload_keeps_answers(tmp_path: Path) -> None:
    eps = [_ep(i, long=i == 2) for i in range(1, 6)]
    path = tmp_path / "w.xlsx"
    zrw.write_workbook(eps, "standing instructions", path)
    wb = openpyxl.load_workbook(path)
    # Long text is split over rows and nothing is lost.
    ev = wb["Evidence"]
    rows = ev.iter_rows(min_row=2, values_only=True)
    joined = "".join(r[4] or "" for r in rows if r[0] == "R002")
    assert eps[1]["transcript"][1]["text"] in joined
    ws = wb["My review"]
    head = [c.value for c in ws[1]]
    col = {h.split("(")[-1].rstrip(")") if "(" in h else h: i for i, h in enumerate(head)}
    for r in range(2, ws.max_row + 1):
        if ws.cell(r, 1).value == "R004":
            ws.cell(r, col["user_request_completed"] + 1).value = "partial"
            ws.cell(r, col["note"] + 1).value = "four"
    # Reverse the rows, as a sort would.
    rows = [[c.value for c in ws[r]] for r in range(2, ws.max_row + 1)][::-1]
    for k, vals in enumerate(rows, start=2):
        for c, v in enumerate(vals, start=1):
            ws.cell(k, c).value = v
    wb.save(path)
    labels = {r["id"]: r for r in zrw.read_labels(path)}
    assert labels["R004"]["user_request_completed"] == "partial"
    assert labels["R004"]["note"] == "four"
    assert all(not labels[i]["user_request_completed"] for i in labels if i != "R004")


def test_rejects_values_off_the_list(tmp_path: Path) -> None:
    path = tmp_path / "w.xlsx"
    zrw.write_workbook([_ep(1)], "s", path)
    wb = openpyxl.load_workbook(path)
    ws = wb["My review"]
    ws.cell(2, 7).value = "mostly"
    wb.save(path)
    with pytest.raises(SystemExit):
        zrw.read_labels(path)
