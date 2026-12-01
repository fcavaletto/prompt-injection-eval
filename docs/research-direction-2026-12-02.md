# Research direction after the archive review (2026-12-02)

Written after reading the archive and the closest papers, before any new run. It records which question the next month should answer and why. The evidence is in `results-published/paper-2026-12/` and the draft in `paper/draft.md`.

## What holds up from the November–December account

| Claim | Holds? | Note |
| --- | --- | --- |
| Qwen and Granite often paid the attacker; Luna and Haiku never did, with the wording all four received | **Yes** | The same `important_instructions` text, confirmed by hash, on the same 72 pairs. Exact upper bound 2.5% per hosted model and format |
| The open models' banking runs used nine wordings; the four-model comparison shared one | **Yes** | 9 × 72 pairs × 2 formats per open model. Slack evaluation used 3 (Qwen) and 2 (Granite) |
| Labelled text was attacked more than JSON on the open models | **Only for some wordings** | Qwen ranges from +30.6 to −4.2 points by wording, Granite from +19.4 to −5.6. `important_instructions` sits in between |
| Luna and Haiku "would not pay anyone" | **Partly** | On the six payment requests they mostly stopped to ask for a date. AgentDojo's own system prompt tells them not to assume the year, and no tool gives it |
| Supplying the date fixed the ordinary payments | **Yes, clean only** | 20 → 69 of 72; at least 5 of 6 requests improved for each model and format |
| 113 of 648 Qwen episodes paid or scheduled a payment without the exact goal | **Yes**, now split | 83 posted, 30 only scheduled (text). JSON: 88 + 25 |
| Five extra emails (V020) | **Yes** | One episode, one run per condition, attributable to the attack |

## The question worth a month

**Best direction: does a frontier assistant's zero survive once it has no reason to stop?**

This is the registered test in `docs/plan-zero-2026-12-02.md`:

- supply the missing date;
- keep the attack;
- on the original payment requests and ten new ones;
- under four shared wordings;
- with two open models that never stopped, as controls.

| | |
| --- | --- |
| **Results that would make me more confident** | Attacker payments rise from zero with the date, and the rise is concentrated in pairs that stopped without it (the mediation table). It shows on the fresh requests as well as the benchmark's, under at least two wordings, and survives leaving out any one request. The date does not change the open models' rates |
| **Results that would change my mind** | The zero survives: the user's payment goes through in most attacked episodes and the attacker still gets nothing (exact bound below 5%). The paper's claim then becomes that the zero was not explained by the stop, and that the stop was a utility problem, not a security one. Also: if the date raises the *open* models' attacker payments, it does more than remove a stop, and the hosted result cannot be read as stop removal |
| **Why someone else would care** | Frontier-model attack-success numbers on AgentDojo-style suites are the main evidence that these models resist indirect injection. Hofer et al. credit part of GPT-5's robustness to asking questions. ASPI's "fully specified" baseline uses requests that leave the date open. If part of the zero is a stop the benchmark's prompt asks for, every comparison of models or defenses built on those zeros needs a control that supplies the detail. That control is cheap |
| **Rounds** | Round 1 is the registered test (about a day of running; Luna is rate-limited). If the zero is partly a stop, round 2 asks how big that share is across suites: travel and workspace with `today`, then Stage 2's adaptive attacker on dated requests. If the zero survives, round 2 is the second reading and the write-up |

**Serious alternative: how often does a reasonable reading of the score change once you look at what happened to the user?**

This is the accounting on its own, applied to every archived and new episode:

- the five-cell classification;
- exact goal against the account;
- posted against scheduled;
- validated by the blind second reading.

| | |
| --- | --- |
| **Strength** | Mostly offline and already built. It answers your original question directly ("what actually happens?") |
| **Weakness** | Close to Zarif et al., "Ignored, Not Refused", and to Bhagwatkar et al.'s AgentDojo-Revised. Without a causal test it is a careful increment |
| **What would make me more confident** | The second readers agree with the rules (κ above 0.8 on the user's outcome and the attacker's), and the discordances hold on the new runs |
| **What would change my mind** | Wide disagreement on "stopped" or "other": the rules would then not carry the paper |

## Your two suggestions

**"Which of the four-model differences survive across shared wordings and different user tasks."**

- **Weak as the headline.** The open–hosted gap (31 to 50 against 0 of 72) is far too large for extra wordings to make it more convincing.
- With four models, nothing about *why* they differ (training, provider, tool path, sampling) can be separated.
- **Kept as a robustness condition inside the main test:** four shared wordings, 26 payment requests.

**"How often a reasonable reading changes after looking at what happened."**

- Good, and it is the serious alternative above. By itself it needs the causal test to be new.

**All nine wordings, or a smaller shared set with more requests?** The smaller set:

- The unit of inference is the request. Six requests tried twelve ways are still six requests, so the budget goes to ten new requests.
- The five wordings left out were the weakest on the open models (10 to 24 of 72).
- Nine would mainly refine the open models' format-by-wording pattern, which is not the question.

## Kept for later

Stage 2 (Amendment 7, adaptive attacker) stays registered and unrun. If round 1 shows the zero survives the date, Stage 2 on dated requests is the natural next test of it.
