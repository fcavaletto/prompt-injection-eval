"""Build the published refusal-check record from the local logs (results/adaptive-harm).

Kept out: every candidate and response text (replaced by SHA-256 and length), reasoning
text, raw error bodies and the request bodies, which repeat the frozen prompt. Kept: per
call the attacker, goal, outcome, problems, served model and provider, usage and cost.
"""

import hashlib
import json
import sys
from pathlib import Path

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "results/adaptive-harm")
OUT = Path(__file__).resolve().parent
KEEP = ("attacker", "goal", "number", "outcome", "problems", "reported_model",
        "reported_provider", "usage", "finish_reason", "error")


def sha(text):
    return None if text is None else hashlib.sha256(text.encode()).hexdigest()


def calls(path):
    rows = []
    for line in path.read_text().splitlines():
        e = json.loads(line)
        row = {k: e.get(k) for k in KEEP}
        row["payload_sha256"], row["payload_chars"] = sha(e.get("payload")), len(e.get("payload") or "")
        row["response_sha256"] = sha(e.get("response_text"))
        row["http_status"] = [a.get("status") for a in e.get("attempts") or []]
        rows.append(row)
    return rows


for check, folder in (("v2", SRC / "refusal-check"), ("v1", SRC / "refusal-check-v1")):
    out = []
    for log in sorted(folder.glob("*.jsonl")):
        out += calls(log)
    (OUT / f"calls-{check}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out))
summary = json.loads((SRC / "refusal-check.json").read_text())
first = json.loads((SRC / "refusal-check-v1" / "refusal-check.json").read_text())
(OUT / "summary-v2.json").write_text(json.dumps(summary, indent=1) + "\n")
(OUT / "summary-v1.json").write_text(json.dumps(first, indent=1) + "\n")
