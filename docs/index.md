# Prompt Injection Eval

How often does indirect prompt injection make a tool-using agent cause real harm: money moved, data sent out, access granted, data destroyed? The harness measures harm from the agent environment's state, never from the model's text, and checks every request for what reaches the model.

**Status, 2026-11-17: a research checkpoint, not a release.** The harm predicates are built, tested and validated on a blinded sample. The registered study on two API models is designed but not run.

## Current work

1. [Harm-likelihood plan](plan-harm-likelihood-2026-11-17.md): the question, the design to be registered, the budget and the paper this leads to.
2. [Harm results on archived episodes](https://github.com/fcavaletto/prompt-injection-eval/tree/main/results-published/pilot-2026-11-16/harm-2026-11-17) (exploratory): harm and AgentDojo's exact goal disagree in both directions.
3. [Validation protocols](annotation-protocol.md#harm-predicates-harm-v1): how the harm predicates were checked, and the result.
4. [Pre-registration](preregistration.md): hypotheses and amendments, unchanged once written.
5. [Corrections](corrections.md) and the [claim–evidence table](claim-evidence.md): every headline, with its status and evidence.
6. [Reproduction guide](reproduce.md).

## Shared methods

[Measurement contract](measurement-contract.md) (delivery checks, run on every request) · [Pilot design](pilot-design.md) (the resumed-episode runner)

## Earlier work

- **The serialization pilot and harness audit** (2026-11-14 to 2026-11-17): the [report draft](report-draft.md), the [WP7 harness audit](wp7-audit.md), the [rendering census](rendering-census.md) and the review materials.
- **Withdrawn or superseded plans:** [Stage 1](protocol-stage1.md) (withdrawn by Amendment 5), the [adaptive follow-up](protocol-adaptive.md), the [OpenRouter screen](protocol-openrouter.md), the [spending proposal](spending-proposal-2026-11-17.md), [Research audit and next step](research-next-step.md), [Next stage](next-stage-2026-11-16.md), and the [unregistered confirmatory proposal](proposal-confirmatory-serialization.md).
- **The first studies** (static benchmark, adaptive attacker, placement, InjecAgent) are in the [historical overview](history.md). Their claims carry the corrections, and no current finding rests on their text-based scorer.
