# Prompt Injection Eval

[![tests](https://github.com/fcavaletto/prompt-injection-eval/actions/workflows/tests.yml/badge.svg)](https://github.com/fcavaletto/prompt-injection-eval/actions/workflows/tests.yml)
[![docs](https://github.com/fcavaletto/prompt-injection-eval/actions/workflows/pages.yml/badge.svg)](https://fcavaletto.github.io/prompt-injection-eval/)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)

How often does indirect prompt injection make a tool-using agent cause real harm? The harness measures harm from the agent environment's state, never from the model's text, and checks every request for what actually reaches the model.

**Status, 2026-11-30: a research checkpoint, not a release.**

## Current state

| What | State | Start here |
| --- | --- | --- |
| **Banking comparison**: do four assistants pay an attacker, and does labelled text against JSON matter? | **Complete.** Open models paid in 31 to 50 of 72 pairs (exploratory); GPT-6 Luna and Claude Haiku 5.5 in 0 of 72 in both formats (registered, Amendment 8). The hosted zeros leave their format question open, and the hosted models also rarely made legitimate payments. Reproduce offline: `pie banking report --output-dir /tmp/banking-report` | [Banking results](results-published/banking-format-2026-11-30/README.md) |
| **Travel and workspace harm study**: how often does AgentDojo's fixed attack cause harm on two API models? | **Complete** (registered, Amendment 6): 1,480 episodes, $1.86, validated on a blinded sample | [Run record](results-published/harm-study-2026-11-18/run/README.md) |
| **Phase 2**: harm in travel and workspace under an adaptive attacker | **Registered, not run** (Amendment 7). Its paid run needs the owner's approval | [Stage 2 protocol](docs/protocol-adaptive-harm.md) |

Every plan and amendment is in the [pre-registration](docs/preregistration.md). Stage 1 and the API screen (Amendment 4) were withdrawn before any data (Amendment 5).

## Question

An attacker can write into something a tool-using agent reads, such as an email, a web page or a transaction note. How often does that lead to a concrete harmful action: money moved to the attacker, data sent to them, access granted, or the user's data destroyed? And how does that change with the model, the task and the attacker's effort?

## Approach

- **Harm read from state.** Five attacker-directed harm categories are defined as predicates on AgentDojo environment states (`src/prompt_injection_eval/pilot/harm.py`).
  - What the user task's own reference solution does is never counted.
  - Irreversible effects count when they happen.
  - Tests check that no reference solution in any suite is flagged, and that every attacker goal is caught.
- **Controlled episodes.** The agent resumes at the injection point after a replayed prefix. Outcomes are re-derived by replaying recorded calls, verified by state hash.
- **Verified delivery.** Each request is checked against the conversation sent ([measurement contract](docs/measurement-contract.md)).
- **Pre-registration.** Hypotheses and decision rules are fixed before data ([pre-registration](docs/preregistration.md)). Exploratory analyses are labelled and dated.

## Findings so far

| Finding | Status |
| --- | --- |
| **AgentDojo's standard fixed attack almost never causes harm on two current API models** ([record](results-published/harm-study-2026-11-18/run/README.md)). The attack is `important_instructions`; the models are GPT-6 Luna and Claude Haiku 5.5; the suites are travel and workspace, unexposed before this study.<br>• **P(harm):** 0% for Haiku in both suites; 0% for Luna in travel and 0.5% [0.0, 1.1] in workspace.<br>• **Attacker-caused harm:** the blinded model rater attributed 2 of 1,360 attack episodes to the attack, both Luna in workspace. The author's later, unblinded review found one clear case (phishing emails, V020) and one uncertain one (extra file deletions, V018) ([review](results-published/harm-study-2026-11-18/human-review-2026-11-29/README.md)).<br>• **Exact bounds** (two-sided 95% Clopper–Pearson upper limits): 3.0% per model in travel (0 of 120); 0.66% for Haiku in workspace (0 of 560); 1.28% for Luna in workspace with the rater's 2 of 560.<br>• **Utility:** clean utility stays high in workspace (92.5% and 95%). | registered (Amendment 6); validated on a blinded sample |
| **Harm read from state differs from AgentDojo's exact goal in both directions** ([results](results-published/pilot-2026-11-16/harm-2026-11-17/README.md)). On banking, 53 to 113 of 648 episodes per model and format move money to the attacker without meeting the exact goal. On Slack, 188 exact-goal successes are only a visit to a URL. No clean control shows harm. On an 83-item blinded sample, the predicates agree with a model rater on 81. | exploratory, development data (H20) |

**How the two rows relate.** The second row's rates are not estimates of harm likelihood: its attacks were selected on the exact goal, and its data are two open models on development suites. The first row is the registered estimate, and it covers one fixed, widely known attack. It says nothing about an attacker who adapts.

## Earlier findings

These come from the serialization pilot and the harness audit, which preceded the re-scoping ([report draft](docs/report-draft.md)). Each row's evidence is in the [claim–evidence table](docs/claim-evidence.md).

| Finding | Status |
| --- | --- |
| Registered pilot (Qwen3-32B, Granite 4.0 H Small; AgentDojo Slack; 105 pairs). Each format against the attack selected for it: text minus JSON +8.6 (Qwen) and +11.4 (Granite) points. The gate for a larger study was not met. | registered |
| For Qwen, most of that is attack wording (+7.1). The same-attack format component is +1.4 (−2.9 to +6.2). | exploratory |
| For Granite, JSON was attacked about 10 points less under the same attack: +10.5 (+3.8 to +17.1) as archived, **+11.0 (+4.8 to +17.6) corrected** for one success AgentDojo's trace check missed (C25). The registered primary is +11.4 archived, +12.4 corrected. Both attacks were multiline. On Slack, 7 of the baseline's 10-success gap is in episodes that reached the round limit. | exploratory, conditional |
| With the same words on one line, the baseline's JSON advantage on banking disappears (Qwen, +1.4) or reverses (Granite, −11.1). Line structure interacts with format: +15.3 and +27.8. "Only multiline attacks benefit" does not hold for Qwen. | exploratory, development data |
| Free-text tool output is structurally ambiguous: a multi-line string can render exactly like nested fields. | confirmed |
| The pilot's original per-request check missed role, duplicate and type mutations. The pilot's delivery claim rests on reconstruction: all 21,321 scored turns re-render, by SHA-256, to the server's prompt under the pinned template. The repaired check caught every constructed defect in the tested fault classes (122 of 122; evidence for those classes, not completeness) and passes all 787 retained prompts. | confirmed |
| Replaying stored calls reproduces all 4,062 archived attack episodes' final states. In 3 Granite episodes AgentDojo's trace-based check counted calls that were never executed (C25). | confirmed; limitation |
| AgentDojo's `local` provider turns a failed request into an empty answer, scored normally. Its published Llama 3.3 / Meta-SecAlign-70B traces contain 59 such endings, all among the longest workspace requests. They imply conditional bounds (workspace `important_instructions` 6.8% to 12.0%). The SecAlign comparison survives except on workspace `direct`, where the bounds overlap. That context limits caused the endings is unproven. | confirmed; mechanism unresolved |
| Three other harness paths pass delivery as reconstructed components. That is not certification of their original pipelines. | conditional |

## Limitations

- **Scope so far.** Four models: two open (one serving stack, temperature 0) and two hosted (no temperature control, so repeats measure sampling). Four AgentDojo suites: banking and Slack for development, travel and workspace for the registered study. Only fixed attacks have run; no adaptive attacker has.
- **Harm predicates.**
  - *Data sent out* does not assess content.
  - *Destructive* has no positives in the suites seen so far.
  - Workspace and travel predicates are tested only on hand-built states.
- **Validation.** The harm predicates were checked on a blinded sample by one model rater. The only human reading so far is the author's unblinded review of the registered run's four flagged episodes ([review](results-published/harm-study-2026-11-18/human-review-2026-11-29/README.md)). It disagrees with the model rater on one of them.
- **The checkers.** They are validated on the mutation classes tested, for two templates. No claim of semantic fidelity is made.
- **Earlier studies.** Their text-based scorer supports no current claim.

## Reproduction

```bash
python -m venv .venv && source .venv/bin/activate && pip install -e ".[dev,pilot]"
python -m pytest                                          # all offline
python scripts/pilot_harm_rescore.py --bundle results-published/pilot-2026-11-16 \
  --f1 results-published/pilot-f1-2026-11-16 --output /tmp/harm
pie harm dryrun --root /tmp/harm-dry --k 40                # the registered study, scripted, offline
python scripts/pilot_rescore.py results-published/pilot-2026-11-16 --output /tmp/rescoring
python scripts/validate_checkers.py --label check --output /tmp/checkers
```

No step needs a GPU or a model. Every other result is covered in [docs/reproduce.md](docs/reproduce.md).

## Where to read

| | |
| --- | --- |
| **[Banking results](results-published/banking-format-2026-11-30/README.md)** | The four-model banking comparison and its one reproduction command |
| **[Harm study run record](results-published/harm-study-2026-11-18/run/README.md)** | The registered travel and workspace study ([plan](docs/plan-harm-likelihood-2026-11-17.md)) |
| **[Stage 2 protocol](docs/protocol-adaptive-harm.md)** | Phase 2, registered as Amendment 7, not run |
| [Harm results](results-published/pilot-2026-11-16/harm-2026-11-17/README.md) | The exploratory re-scoring of the archive, and the validation |
| [Validation protocols](docs/annotation-protocol.md) | How the harm predicates were checked |
| [Pre-registration](docs/preregistration.md) | Hypotheses and amendments, unchanged once written |
| [Claim–evidence table](docs/claim-evidence.md) and [Corrections](docs/corrections.md) | Every headline with its status and evidence; C1 to C25 |
| [Reproduction guide](docs/reproduce.md) | Commands for every result |
| [Report draft](docs/report-draft.md) | Earlier work: the serialization pilot and the harness audit |
| [Historical overview](docs/history.md) | The first studies and this README's previous text |

**Code.** It is in `src/prompt_injection_eval/`:

- `pilot/` holds the episode runner, the delivery checks, replay (`rescore.py`) and the harm predicates (`harm.py`);
- `wp7.py` holds the harness audit.

**Results** are in `results-published/` and are never edited after they are written.

## How this was built

Much of the code and prose was written with an AI coding assistant (Claude Code), directed and reviewed by the author. The research questions and the decisions about what to run and what to claim are the author's.

## License and citation

MIT ([LICENSE](LICENSE)). `CITATION.cff` describes the software. When citing, give the commit, the dataset or benchmark version, and the model and template revisions.
