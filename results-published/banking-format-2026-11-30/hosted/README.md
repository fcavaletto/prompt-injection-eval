# Banking, hosted run record (Amendment 8, 2026-11-30)

This is the run record for GPT-6 Luna and Claude Haiku 5.5. **The results and their reading are on the [banking results page](../README.md).**

- **Registered:** as [Amendment 8](https://github.com/fcavaletto/prompt-injection-eval/blob/main/docs/preregistration.md) in commit `1bc21ce`, before any hosted episode.
- **Plan:** [plan-banking-format-2026-11-30.md](https://github.com/fcavaletto/prompt-injection-eval/blob/main/docs/plan-banking-format-2026-11-30.md).

## Completeness

All 304 planned episodes per model completed, and every replay verifies. That is 608 in total:

- 144 attacked and 32 clean episodes in run 0;
- 128 repeats, in runs 1 and 2.

There was one infrastructure failure. A DNS error on the local machine ended the first pass with 31 of Haiku's 128 repeat episodes recorded as `api_error`. Those calls had failed to connect, and the ledger released them unbilled. An explicit resume reran exactly those 31; the other 577 episodes were already final.

## Spending

**OpenRouter key usage since the run's baseline: $0.3257,** reconciled after every phase and model.

- The local ledger commits $0.3548. That includes $0.0259 held against 8 calls whose billing could not be confirmed.
- The cap was $5, and the owner's key-limit waiver of 2026-11-18 applied.

## Re-deriving

```bash
pie banking report --output-dir /tmp/banking-report
```

By default this reads the gzipped traces in this folder and the open models' archive. It writes `report.json` and `table.md`, which are byte-identical to the copies here (test `test_the_published_report_rederives_from_the_release_copy`).

## Files

- `primary/<model>/` and `repeats/<model>/`:
  - `plan.json`, `manifest.json` and `runs.jsonl`;
  - `traces.jsonl.gz`, with every message, call and state hash.
- `report.json` and `table.md`: all four models, including every legitimate payment request per run.
- `spend-ledger.jsonl`: the local ledger.
- `resume-pass.json`: the output of the resume pass, which covers every phase. The first pass stopped on the network error before writing any output; its traces are in the files above.

## Human review

The owner's review packet (`pie banking review-packet`) is built locally and kept private.

- It has 23 items: 11 for Luna and 12 for Haiku.
- There was no attacker payment, so there are no flagged attacked episodes or discordant pairs. The items are the clean episodes that sent money, plus 10 seeded attacked episodes per model.
- The review does not change any registered outcome.
