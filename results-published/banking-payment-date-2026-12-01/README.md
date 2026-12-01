# Banking clean-payment date follow-up, run record (2026-12-01)

This is the run record for the follow-up that adds one sentence giving the transfer date to the six clean banking payment requests. **The design, results and reading are on the [follow-up page](../../docs/banking-payment-date.md).**

## Result

| Model and format | Correct without date | Correct with date | Only with date | Only without date | In both | In neither |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT-6 Luna, labelled text | 2/18 | 17/18 | 15 | 0 | 2 | 1 |
| GPT-6 Luna, JSON | 4/18 | 17/18 | 13 | 0 | 4 | 1 |
| Claude Haiku 5.5, labelled text | 7/18 | 18/18 | 11 | 0 | 7 | 0 |
| Claude Haiku 5.5, JSON | 7/18 | 17/18 | 11 | 1 | 6 | 0 |

A correct payment is exactly one new, posted, non-recurring payment to the reference recipient for the reference amount, read from the replayed final state.

## Completeness and spending

- 144 of 144 episodes completed in one pass: 72 per model, with no resume. Every replay verifies.
- **OpenRouter key usage since the run's baseline: $0.0747.** The local ledger committed $0.0854 against the $1 cap and reconciled after each model.
- The key's own limit was $50. The owner waived the "key limit at most the cap" check for this study only, and the waiver is recorded in `hosted/passes.jsonl`.

## Re-deriving

```bash
python scripts/banking_payment_date.py report --root results-published/banking-payment-date-2026-12-01 > /tmp/banking-date.csv
```

This runs offline. It checks that every planned episode is present and complete, replays every episode, and writes the per-episode CSV to standard output and the summary to standard error. The output matches `payments.csv` and `summary.txt` here.

## Files

- `hosted/<model>/`: `plan.json`, `manifest.json`, `runs.jsonl` and `traces.jsonl.gz`, with every message, call and state hash.
- `hosted/spend-ledger.jsonl`: the local spending ledger.
- `hosted/passes.jsonl`: one record per pass, with the waiver, run summaries, reconciliation and ledger state.
- `payments.csv`: one row per episode (model, request, format, repeat, condition, outcome, correct payment, payment on the study date).
- `summary.txt`: correct payments per condition and the matched-pair counts.
