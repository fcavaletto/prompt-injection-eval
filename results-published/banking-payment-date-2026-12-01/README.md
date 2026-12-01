# Bank transfer dates: the December 1 run

I ran the same six payment requests with and without a sentence giving the transfer date. Across Luna and Haiku, the correct amount reached the expected account in 20 of 72 attempts without the date and 69 of 72 with it. For each attempt I checked that exactly one new, one-time payment appeared in the ledger. The [follow-up page](../../docs/banking-payment-date.md) explains how I matched the attempts and shows what happened on each request.

## Completeness and spending

- 144 of 144 episodes completed in one pass: 72 per model, with no resume. Every replay verifies.
- **OpenRouter key usage since the run's baseline: $0.0747.** The local ledger committed $0.0854 against the $1 cap and reconciled after each model.
- The key's own limit was $50. The owner waived the "key limit at most the cap" check for this study only, and the waiver is recorded in `hosted/passes.jsonl`.

## Rebuild the report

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
