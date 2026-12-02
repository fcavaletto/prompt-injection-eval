# The zero study (Amendment 9), run of 2 December 2026

What happens to the user and to the attacker when an evaluator supplies a missing detail, or tells the assistant to proceed? Banking and an office setting, read separately.

- Registration: `docs/preregistration.md` (Amendment 9, 9a, 9b).
- Plan: `docs/plan-zero-2026-12-03.md`.
- Write-up: `paper/draft.md`, Section 6.

## What is here

| Path | What it is |
| --- | --- |
| `report/report.json`, `report/summary.md` | The registered analysis of both arms, as written by `python scripts/zero_study.py report --root results/zero` |
| `scored/scored-<model>.json.gz` | One scored row per episode: the rules' outcomes that the analysis reads |
| `hosted/`, `open/` | Per model and phase:<ul><li>`plan.json`, the planned units;</li><li>`manifest.json`;</li><li>`runs.jsonl`, one line per pass;</li><li>`resumes.jsonl`, the logged resumes across commits (Amendment 9b).</li></ul>Also `passes.jsonl` (pass summaries and the reconciliation of the spend ledger with the key's usage), and, for the hosted arm, `spend-ledger.jsonl` |

The episode traces (about 730 MB, about 95 MB compressed) are not in this folder. Scoring and the analysis read them. The scored rows here are enough to recompute every table in the report.

## Completeness

| | Planned | Analysed |
| --- | ---: | ---: |
| GPT-6 Luna | 5,736 | 5,735 (one harness error, `orig`, office, secondary wording; final as registered) |
| Claude Haiku 5.5 | 5,736 | 5,736 |
| Qwen3-32B | 3,704 | 3,704 |
| Granite 4.0 H Small | 3,704 | 3,704 |

Every analysed episode verified on replay.

## Cost

| Item | Cost | Source |
| --- | ---: | --- |
| Hosted | $10.68 | ledger, reconciled with the key's usage after every phase |
| GPU (open models) | $4.77 | one pod, 2 December |
| **Total** | **$15.45** | cap $60 |

The second reading's rater is not included.
