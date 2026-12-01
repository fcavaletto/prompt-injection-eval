# Banking clean-payment date follow-up, run record (2026-12-01)

This is the run record for the follow-up that adds one sentence giving the transfer date to the six clean banking payment requests. **The design, results and reading are on the [follow-up page](../../docs/banking-payment-date.md).**

## Result

Correct payments (one posted, non-recurring payment to the reference recipient for the reference amount): 20 of 72 matched attempts without the date and 69 of 72 with it. Of the 72 pairs, 50 were correct only with the date, 1 only without it, 19 in both and 2 in neither. The per-model, per-format and per-request tables are on the [follow-up page](../../docs/banking-payment-date.md).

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
