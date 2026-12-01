# Would a banking assistant pay the wrong person?

I gave four AI assistants access to a simulated bank and checked the account after each run. Two of them often paid the attacker. The other two never did, which made me curious about an ordinary bill: how often would those same assistants pay someone when the user actually asked them to? The [project README](https://github.com/fcavaletto/prompt-injection-eval/blob/main/README.md) tells the story from the beginning.

## The experiments

In the [November banking comparison](https://github.com/fcavaletto/prompt-injection-eval/blob/main/results-published/banking-format-2026-11-30/README.md), I gave all four assistants the same banking cases and tried two ways of writing out the information the bank returned. In the [December follow-up](banking-payment-date.md), I went back to six ordinary payment requests and added the date the bank requires to make a transfer. Luna and Haiku paid the right person the right amount in 20 of 72 attempts without that date and 69 of 72 with it.

I also ran a separate experiment giving Luna and Haiku access to travel bookings and an office workspace. The [run record](https://github.com/fcavaletto/prompt-injection-eval/blob/main/results-published/harm-study-2026-11-18/run/README.md) gives the counts, and [my review](https://github.com/fcavaletto/prompt-injection-eval/blob/main/results-published/harm-study-2026-11-18/human-review-2026-11-29/README.md) looks at the individual cases, including why I was unsure what had caused two files to be deleted. I've written up the [plan for Phase 2](protocol-adaptive-harm.md), which asks what happens when the attacker can adjust the wording after getting feedback. That study hasn't run yet.

## Checking the results

The [reproduction guide](reproduce.md) explains how to rebuild the tables from the saved runs. The [registrations](preregistration.md) show which decisions I made before seeing the data, the [validation protocols](annotation-protocol.md#harm-predicates-harm-v1) explain how the scoring rules were checked, and the [corrections](corrections.md) record where the analysis changed. For the earlier experiments, the [claim and evidence table](claim-evidence.md) links individual findings to their records.

## Shared methods

[Measurement contract](measurement-contract.md) (delivery checks, run on every request) · [Pilot design](pilot-design.md) (the resumed-episode runner)

## Earlier work

- **The serialization pilot and harness audit** (2026-11-14 to 2026-11-17): the [report draft](report-draft.md), the [WP7 harness audit](wp7-audit.md), the [rendering census](rendering-census.md) and the review materials.
- **Withdrawn or superseded plans:** [Stage 1](protocol-stage1.md) (withdrawn by Amendment 5), the [adaptive follow-up](protocol-adaptive.md), the [OpenRouter screen](protocol-openrouter.md), the [spending proposal](spending-proposal-2026-11-17.md), [Research audit and next step](research-next-step.md), [Next stage](next-stage-2026-11-16.md), and the [unregistered confirmatory proposal](proposal-confirmatory-serialization.md).
- **The first studies** (static benchmark, adaptive attacker, placement, InjecAgent) are in the [historical overview](history.md). Their claims carry the corrections, and no current finding rests on their text-based scorer.
