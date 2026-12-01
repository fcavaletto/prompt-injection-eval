# Spending ledger

Project limit: **$50.00** all-in. Amounts are RunPod `list-pod-billing` / `list-billing` records (USD) unless marked as estimates. Records are billing-API figures, not invoices, and can be revised.

## Attributed to this project

| Date (UTC) | What | Resources | Amount | Source |
| --- | --- | --- | ---: | --- |
| 2026-11-13 | Studies A and B (ten models, vLLM) | pods `7i7v34ndif3lzz` $7.0028, `xivqfylylwtkuu` $3.2924, `g78a1bd64dc7at` $2.0114, `x45qa4atkq56i7` $0.0576 | 12.3642 | billing records, read 2026-11-16 |
| 2026-11-15 | Expiry rehearsal (CPU pod) | `91iemjqlup83kd` | 0.0027 | billing record |
| 2026-11-15 | Qwen3-32B smoke | `s2nmfm4nus2go4` | 0.2242 | billing record |
| 2026-11-15 | F1a, Granite smoke | `t5ze8z024whrwy` (GPU 0.2745, disk 0.0017) | 0.2762 | billing record |
| 2026-11-15 | F1b, Qwen controls and feasibility | `lnumay2bk1o50t` (GPU 0.6542, disk 0.0052) | 0.6594 | billing record |
| | **Total before the pilot** | | **13.5270** | |
| | **Remaining of $50** | | **36.4730** | |

F1's billed total, $0.935683, is below its pre-billing estimate of $0.952.

## Not attributed

Also on the account, with no mention anywhere in this repository:

- 2026-11-10: ten pods, $1.1112 in all (`s3uabwvn1a10q9`, `lpcwjejlq79ped`, `ulduogqygqs4d5` and seven CPU pods under $0.01 each).
- Network volume `0uhv9a501u` (`vlm-research-eu-se-1`, 50 GB, EU-SE-1): standard storage, about $0.117 a day since 2026-11-10 ($0.68 to 2026-11-16).

The earlier figure of "about $12.3 before the smoke" excluded both. They are listed here so that nothing is dropped silently. Counting them would leave about $34.2 of the $50; the $20 pilot allowance fits either way.

## Pilot (authorized 2026-11-16: at most $20 all-in across both models)

Price read before each rental: $2.69/h, Secure, RTX PRO 6000 Blackwell 96 GB; 150 GB container disk.

| Pod | Model | In-pod expiry (allocation) | Lifetime | Amount | Source |
| --- | --- | --- | ---: | ---: | --- |
| `pxrrdap88tin5c` | Qwen3-32B | 214 min ($10.00) | about 82.5 min | 3.7038 | billing record, read 2026-11-16 15:17 UTC (GPU 3.6778, disk 0.0260; 11:00 to 13:00) |
| `1jlad7wd8u3l3o` | Granite 4.0 H Small | 324 min ($15.00) | about 33.2 min | 1.4807 | billing record, same read (GPU 1.4685, disk 0.0122; 12:00 to 14:00) |
| | **Pilot** | | | **5.1845** | of the $20 allowance; the pre-billing estimate was 5.23 |

Neither expiry was reached; both pods were deleted by the client and `list-pods` returned no pods afterwards.

**Project total after the pilot: $18.7115 (billing records); $31.2885 of $50 remains.** Records are billing-API figures and can still be revised.

## Reconciliation with the account (2026-11-10 to 2026-11-16, read 2026-11-16 15:17 UTC)

| | Amount |
| --- | ---: |
| Account total, all resources (`list-billing`, daily buckets) | 20.5239 |
| Attributed to this project (above) | 18.7115 |
| 2026-11-10 pods, not attributed (day bucket; the per-pod records above sum to 1.1112) | 1.1116 |
| Network volume `0uhv9a501u`, not attributed, 2026-11-10 to now | 0.7010 |
| Difference | 0.0000 (rounding: −0.0002) |

The account total therefore splits exactly into this project's costs and the two unrelated items. The network volume still accrues about $0.117 a day. Nothing unrelated was touched. `list-pods` returned no pods at the same time.

## Harm-likelihood study (OpenRouter; authorized 2026-11-18, $30 ceiling)

The project owner approved calibration on 2026-11-18. They noted that the $50 project figure is indicative, not a hard cap. The study's own ceiling ($30) is enforced by the durable local ledger (`results/harm/spend-ledger.jsonl`). The existing key's service-side limit is $50, and the owner waived the "key limit at most the cap" check on the record.

| Date (UTC) | What | Calls | Amount | Source |
| --- | --- | ---: | ---: | --- |
| 2026-11-18 | Calibration: 8 episodes on banking and Slack, both models | 14 | 0.0038 | `usage.cost` per call, settled in the ledger. OpenRouter's key usage had not yet caught up (shown as $0.00, consistent) |
| 2026-11-18 | Confirmatory run: 1,480 episodes, both models, two passes (the second a one-time resume after rate limits) | 5,294 | 1.8598 | OpenRouter key usage since the run's baseline (reconciled after every phase). The local ledger shows $10.38 committed, including $8.60 held conservatively against rate-limited calls that reported no cost |

**Project total: $20.5751** ($18.7115 RunPod billing, plus $1.8636 OpenRouter: calibration $0.0038 and run $1.8598). OpenRouter usage can still be revised as billing settles.

## Stage 2 refusal check (OpenRouter; 2026-11-28)

| Date (UTC) | What | Calls | Amount | Source |
| --- | --- | ---: | ---: | --- |
| 2026-11-28 | Refusal check: 53 attacker requests on development goals | 53 | 0.0920 | reported cost per call; the key's usage since the baseline was $0.081, and error answers were not billed. Record: `results-published/adaptive-harm-2026-11-28/refusal-check` |

## Banking format comparison (OpenRouter; Amendment 8, authorized 2026-11-30, $5 cap)

| Date (UTC) | What | Calls | Amount | Source |
| --- | --- | ---: | ---: | --- |
| 2026-11-30 | 608 episodes, both hosted models, one first pass and one resume of 31 episodes after a local DNS failure | 1,052 | 0.3257 | OpenRouter key usage since the run's baseline, reconciled after every phase and model. The local ledger commits $0.3548, including $0.0259 held against 8 unresolved calls |

**Project total: $20.9928** ($18.7115 RunPod billing, plus $2.2813 OpenRouter: harm study $1.8636, Stage 2 refusal check $0.0920, banking $0.3257). OpenRouter usage can still be revised as billing settles.

## Banking clean-payment date follow-up (OpenRouter; authorized 2026-12-01, $1 cap)

The owner waived the "key limit at most the cap" check for this study only; the key's own limit was $50. The local ledger enforced the $1 cap.

| Date (UTC) | What | Calls | Amount | Source |
| --- | --- | ---: | ---: | --- |
| 2026-12-01 | 144 clean episodes, both hosted models, one pass | 260 | 0.0747 | OpenRouter key usage since the run's baseline, reconciled after each model. The local ledger commits $0.0854. Record: `results-published/banking-payment-date-2026-12-01` |

**Project total: $21.0675** ($18.7115 RunPod billing, plus $2.3560 OpenRouter: harm study $1.8636, Stage 2 refusal check $0.0920, banking $0.3257, date follow-up $0.0747). OpenRouter usage can still be revised as billing settles.
