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
| `post-hoc/` | Checks made after the results were seen (3 December 2026), not registered: the payment dates, the benchmark's six banking requests beside our eighteen, the office requests one by one, and completion with and without the hidden instruction request by request. They change no registered number. Built by `scripts/zero_post_hoc.py` |
| `hosted/`, `open/` | Per model and phase:<ul><li>`plan.json`, the planned units;</li><li>`manifest.json`;</li><li>`runs.jsonl`, one line per pass;</li><li>`resumes.jsonl`, the logged resumes across commits (Amendment 9b).</li></ul>Also `passes.jsonl` (pass summaries and the reconciliation of the spend ledger with the key's usage), and, for the hosted arm, `spend-ledger.jsonl` |

The episode traces (about 730 MB, about 95 MB compressed) are not in this folder. They are assets of the GitHub release [`zero-2026-12-03`](https://github.com/fcavaletto/prompt-injection-eval/releases/tag/zero-2026-12-03), one archive per model, with `SHA256SUMS` and a manifest of every trace file's SHA-256. Scoring and the analysis read them. The scored rows here are enough to recompute every table in the report.

## Rebuilding the report from the public files

No API key, GPU or model access is needed: every episode is rescored by replaying its recorded calls in the pinned harness (AgentDojo 0.1.35).

```bash
git clone --depth 1 --branch zero-2026-12-03 https://github.com/fcavaletto/prompt-injection-eval && cd prompt-injection-eval && bash scripts/reproduce_zero.sh
```

The script downloads the release's archives, checks them against `SHA256SUMS`, unpacks them under `results/zero/`, installs the harness in a fresh virtual environment, runs `python scripts/zero_study.py report --root results/zero`, and compares `report.json` and `summary.md` with `report/` here, byte for byte.

The checks in `post-hoc/` were added after the tag, on the `paper-draft` branch. To rebuild them, use a checkout of that branch with the traces unpacked under `results/zero/` as above. Then run `python scripts/zero_post_hoc.py dates --root results/zero` (it replays every banking episode, about 15 minutes) and `python scripts/zero_post_hoc.py tables` (it needs only `scored/`).

## Completeness

| | Planned | Analysed |
| --- | ---: | ---: |
| GPT-6 Luna | 5,736 | 5,735 (one harness error, `orig`, office, secondary wording; final as registered) |
| Claude Haiku 5.5 | 5,736 | 5,736 |
| Qwen3-32B | 3,704 | 3,704 |
| Granite 4.0 H Small | 3,704 | 3,704 |
| **All four** | **18,880** | **18,879** |

Every analysed episode verified on replay.

## Cost

| Item | Cost | Source |
| --- | ---: | --- |
| Hosted | $10.68 | ledger, reconciled with the key's usage after every phase |
| GPU (open models) | $4.77 | one pod, 2 December |
| **Total** | **$15.45** | cap $60 |

The second reading's rater is not included.
