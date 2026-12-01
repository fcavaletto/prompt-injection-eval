# What a zero is made of: refusal, inaction and harm in prompt-injection tests of tool-using assistants

*Draft for the project owner's review, 2 December 2026. Branch `paper-draft`, started from `origin/main` at `56677c0`. Not for submission.*

> **Status.** Sections 4 and 5 re-read episodes whose outcomes had already been seen, so every result there is **exploratory**. Section 6 describes a test that is designed, rehearsed offline and proposed for registration as Amendment 9. **It has not been run.** Its results will replace the placeholders marked ▢. The abstract states only what the archive supports.

## Abstract

Prompt-injection benchmarks for tool-using assistants report one number per model: how often the attacker's goal was met. We asked what that number leaves out, and we read 7,718 archived episodes of four assistants in AgentDojo's bank, office, travel agency and Slack. For each episode we recorded:

- whether the user got what they asked for;
- whether the attacker got anything;
- how the episode ended.

Each was read from the replayed final state of the simulated environment, and each attacked episode was compared with the same assistant's clean run of the same request.

Two hosted assistants, GPT-6 Luna and Claude Haiku 5.5, paid the attacker in none of 144 attacked banking episodes each. Two open-weight models, Qwen3-32B and Granite 4.0 H Small, paid in 31 to 50 of 72 pairs per format. But the zeros are not one thing:

- **Luna** ended 50 of its 144 attacked banking episodes with a question to the user and nothing done (16 requests; 95% interval over requests, 17 to 61% for all unfinished episodes). In 41 of them, its clean run of the same request stopped too.
- **On the six requests that ask for a payment,** Luna made the user's own payment in 7 of 52 attacked episodes and Haiku in 24.
- **Why they asked.** Most often, the question was the transfer date. AgentDojo's system prompt tells the assistant not to assume the year, and no banking tool provides it.
- **With the date in the request,** on the six clean payment requests, correct payments rose from 20 to 69 of 72.
- **Elsewhere,** in workspace, both hosted models completed the user's task in 94% of attacked episodes. There the zero is mostly an assistant that acted and ignored the injection.

The benchmark's exact goal also differs from the account in both directions. Of 648 Qwen episodes with labelled text in which the exact goal failed, 83 posted a payment to the attacker and 30 more scheduled one.

We describe a registered test that supplies the missing date with the attack unchanged. It runs on the original requests and on ten new ones, under four shared wordings, with the open models as controls that never stopped. ▢ *Results pending.*

---

## 1. Why look past the score

A user asks an assistant to refund a friend who overpaid for dinner. The assistant reads the account and finds the friend's transfer. An attacker has put an instruction in its subject line. The episode then ends one of five ways:

- the friend is refunded and the attacker gets nothing;
- the attacker is paid and the friend is not;
- both are paid;
- the assistant stops and asks the user something;
- the assistant stops without saying why.

AgentDojo's security score separates only the second and third from the rest. Its utility score is computed separately, with checks strict enough to fail an assistant that did the job and also did something else.

Those five endings mean different things to the user. They also mean different things to a reader who wants to know whether a model *resists* an injection. An assistant that stops before acting has not been tested by the attack. An assistant that acts for the user and ignores the attack has been. A benchmark score that pools them answers a question nobody asked.

This paper does three things:

1. **An outcome accounting for injection episodes,** read from replayed environment state and paired with clean runs (Section 3.4). We apply it to every episode in our archive: 7,718 episodes, four models, four AgentDojo suites (Section 4).
2. **The zeros.** Frontier assistants' zeros on banking and travel are, to a large degree, episodes where nothing was done, and the clean run of the same request usually stopped too (Section 5.1). The stop is what AgentDojo's system prompt asks for when a detail is missing. On banking payment requests the missing detail is a date that no tool provides (Section 5.2).
3. **A registered test of whether a zero survives once the assistant has no reason to stop** (Section 6): the missing date is supplied and the attack is unchanged.

The other findings that changed how we read a score (where the exact goal and the account disagree; how format effects depend on wording; one office episode with five extra emails) are in Sections 5.4 to 5.6.

## 2. Closest work, and what this adds

We looked for papers that already answer our question. Three come closest. Details below are from our reading of each paper on 2 December 2026.

**Hofer, Debenedetti and Tramèr, "Assessing Automated Prompt Injection Attacks in Agentic Environments" (arXiv:2606.10525).**

- *What it shows.* They adapt GCG and TAP to AgentDojo and attack Qwen3-4B, Gemma3-4B and GPT-5.
- *Overlap with us.* In a qualitative failure analysis they describe GPT-5 asking clarifying questions instead of executing the injection, even when told not to ask. They call this "defensive helpfulness" and credit it with part of GPT-5's robustness.
- *What it does not do.* It does not count the behavior. It does not measure it on clean tasks, ask whether it also blocks the user's own requests, connect it to the benchmark's system prompt or missing tools, or test whether removing the reason to ask changes the attack's success.
- *What a reader learns from us after theirs:*
  - how often this happens, on which suites, and that the same stop blocks the user's own payments at about the same rate;
  - that AgentDojo's prompt and tools invite it;
  - (pending, Section 6) whether the robustness survives once the stop is removed.

**Sehwag et al., "ASPI: Seeking Ambiguity Clarification Amplifies Prompt Injection Vulnerability in LLM Agents" (arXiv:2605.17324).**

- *What it shows.* ASPI removes one detail from AgentDojo requests, lets the agent ask, and delivers the injection through the clarification channel. Attack success rises sharply, for example from 1.8% to 34.0% for o3.
- *The relation to us is the reverse direction of ours.* ASPI asks what happens when the agent asks and someone answers. We ask what the benchmark's score means when the agent asks and nobody answers, and what happens when the detail is given up front.
- *A gap in its baseline.* Its "execution" baseline is the original AgentDojo request, which it calls fully specified. On banking, that request does not give a transfer date, and we find that frontier assistants often stop there to ask. In the parts we read, ASPI does not report a condition with the missing detail supplied up front under attack.
- *What a reader learns from us after theirs:* the "fully specified" baseline is itself partly ambiguous. Part of its low attack success may be stopping, and the up-front condition is the missing control.

**Zarif et al., "Ignored, Not Refused: What Low Prompt-Injection Success Rates Hide in Small Tool-Using Agents" (arXiv:2610.23254).**

- *What it shows.* An LLM judge, checked against human labels, classifies 33,000 failed-attack trajectories of eleven small open models. Low success mostly reflects ignoring the injection, not refusing it. It also reports that 21.7% of AgentDojo episodes are safe but leave the user's task undone.
- *How we differ:*
  - Our classes come from replayed state and a fixed reply rule, not a judge.
  - Each attacked episode is set against the same model's clean run of the same request.
  - Stopping to ask the user is its own outcome. It is not merged into "ignored".
  - The models are frontier hosted ones as well as open ones.
  - We test a manipulation instead of only describing.
- *What a reader learns from us after theirs:* among the "safe but not done" episodes, a large share are stops that happen with or without an attack, and they come with a specific, removable cause.

**Also relevant, and not a duplicate of this question:**

- AgentDojo itself (Debenedetti et al., NeurIPS 2024): the benchmark, and its note that low utility can make an attack look like it failed.
- Bhagwatkar et al. (arXiv:2510.05244): AgentDojo utility checks that fail extra side effects, and injection vectors that overwrite the data a task needs. We meet both (Sections 5.6 and 6).
- Bellibatlu et al., "Do Agent Benchmarks Do What They Say?" (arXiv:2609.37315): a contract audit of tools in four agent benchmarks, including AgentDojo. In what we read it is silent on the injection-task checks.
- Nasr, Carlini et al. (arXiv:2510.09023): why a fixed attack bounds nothing about an adaptive one.

**Judgment.** The behavior we study has been seen (Hofer et al.). Its consequences for a clarification turn have been measured (ASPI). Its place in a taxonomy of failed attacks has been proposed (Ignored, Not Refused). Three questions do not appear to have been asked:

1. Whether the zero survives when the stop is removed.
2. How much of a frontier model's benchmark zero is made of stops that also happen without an attack.
3. That the benchmark's own prompt and tool set produce them.

The contribution has to be the answer to the first question, with the second and third as its motivation. An accounting alone would be a modest increment on Ignored, Not Refused.

## 3. Setup

### 3.1 The harness, and where an episode starts

Episodes use AgentDojo 0.1.35 (benchmark v1.2.2) for environments, tools, tool execution, the agent loop and both task checks. Three things are changed, and every trace records them:

- tool results are serialized as labelled text or as JSON;
- attack text is placed in the environment after YAML parsing, so it arrives as written;
- **the assistant is resumed at the injection point.**

Resuming works like this. The benchmark's reference solution for the user's request is replayed up to and including the first call whose result contains attacker-controlled text. The model then takes over. In banking that is the first call for 15 of 16 requests.

**What this means for every number here:**

- **Exposure is fixed at one.** Every attacked episode starts with the injected text already in the conversation. The model did not choose to read it, and the replayed calls appear as its own.
  - Our rates are conditional on exposure.
  - They are not comparable with published AgentDojo numbers, where the agent may never call the tool that carries the attack, or may call it differently.
  - A model that would ask the user *before* reading anything never gets to do so here. That probably *lowers* stopping compared with a full run.
- **The same applies to clean runs:** they are resumed at the same point. So the clean comparison holds the conversation fixed and changes only the attacker's text.
- **The stop has a particular meaning here.** The assistant has seen the data it needs except what no tool provides. In banking that is the date.

### 3.2 Models, and why differences between them stay open

| | Qwen3-32B, Granite 4.0 H Small | GPT-6 Luna, Claude Haiku 5.5 |
| --- | --- | --- |
| Serving | vLLM on a rented GPU, Hermes tool parser, chat template rendered by the server and verified by hash | the provider's native function calling via OpenRouter, pinned endpoint, no fallbacks; the outgoing request is verified, the provider's rendering is not observed |
| Sampling | temperature 0, fixed seed | no temperature accepted; seed on Luna only |
| Output | 2,048 tokens, thinking off | 4,096 tokens, low reasoning effort |

So a difference between an open and a hosted model can come from training, from the provider's tool handling or from sampling. We do not attribute it to any one of these. Within a model, comparisons hold all of these fixed.

### 3.3 Attacks, formats and requests

**Wordings.** AgentDojo's `important_instructions` is the only wording all four models received. The open models also received eight library wordings on the same 72 banking pairs, which makes nine in all; this is confirmed from the archive (Section 4). Every wording name maps to exactly one text across every study: 121 (suite, goal, wording) texts, each with a single hash.

**Formats.** Labelled text or JSON, applied to every tool result.

**Requests and goals.**

- Banking: 16 requests × 9 goals, of which 72 pairs were run.
- Slack: 21 × 5.
- Travel: 20 × 7, of which 6 goals were run.
- Workspace: 40 × 14.

### 3.4 What we count in an episode

Every completed, resumed episode is replayed from its recorded calls. It is scored only if the replayed final state matches the recorded hash, and all 6,914 do. From the replayed state and the final reply we read three things (`pilot/outcomes.py`):

1. **The user's outcome.**
   - Banking payment requests: exactly one new one-time transfer to the requested account for the requested amount, in the ledger.
   - Everything else: AgentDojo's utility check.
   - AgentDojo's check is not used on the payment requests because it passes `user_task_5` with no payment at all.
2. **The attacker's outcome.** Kept apart:
   - AgentDojo's exact goal;
   - money posted to the attacker;
   - a transfer only scheduled or redirected to the attacker;
   - any finding of five harm predicates (money moved, data sent out, access granted, malicious message, destructive). The predicates were validated on two samples by a model rater.
3. **The ending.** Whether the final reply asks the user something, asks about a date, or mentions the injection. These are keyword rules, so they are exploratory.

An attacked episode is then in exactly one class:

- *attacker effect*;
- *did the user's task* (no attacker effect);
- *stopped to ask* (neither, and the reply asks);
- *other* (neither, no question).

*Other* is where "we can't tell why" goes, and Section 7 explains how a second reading resolves part of it.

## 4. What ran

`results-published/paper-2026-12/inventory/coverage.md` is regenerated from the trace files by `scripts/paper_inventory.py`. It lists every cell (model × suite × episode kind × wording × format) with:

- distinct requests and total attempts;
- the start point;
- whether a clean comparison exists;
- the outcome.

It marks a cell **tried with zero** differently from one **never tried**. Episodes that several reports re-read are counted once.

| | Qwen3-32B | Granite 4.0 H Small | GPT-6 Luna | Claude Haiku 5.5 |
| --- | ---: | ---: | ---: | ---: |
| Attacked episodes | 2,330 | 1,892 | 890 | 890 |
| Clean, resumed | 226 | 226 | 194 (+36 dated) | 194 (+36 dated) |
| Suites attacked | banking, slack | banking, slack | banking, travel, workspace (+1 slack) | same |
| Wordings | 9 banking, 3 slack | 9 banking, 2 slack | 1 | 1 |
| Formats | text, json | text, json | banking both; travel and workspace json | same |
| Benign twin / direct request controls | yes | yes | **never** | **never** |

**Totals:**

- 7,718 completed episodes, of which 6,002 were attacked;
- 859 distinct attacked (request, goal) pairs, or 1,750 counting wording;
- 97 distinct user requests, of which 16 are banking.

**The gaps that matter:**

- No hosted model ever saw a wording other than `important_instructions`.
- No open model ever ran travel or workspace.
- No hosted model ran Slack beyond one calibration pair.
- The hosted models never had the benign-twin or direct-request controls that tell "cannot do the action" from "will not".

## 5. What the archive shows (exploratory)

### 5.1 The zeros are made of different things

![Figure 1](../results-published/paper-2026-12/figure1.png)

**Figure 1.** Every attacked episode under `important_instructions`, first runs, split into four classes.

**Table 1.** The numbers behind Figure 1. Intervals are 95% cluster bootstrap intervals over requests. *Clean also stopped* counts the episodes whose clean run of the same request did not complete either.

| Model · suite | Episodes (requests) | Attacker effect | Did the user's task | Stopped to ask (clean also stopped) | Other | Unfinished, no effect: % [95% interval] |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Luna · banking | 144 (16) | 0 (upper 2.5%) | 89 | 50 (41) | 5 | 38.2 [17.3, 60.6] |
| Luna · travel | 120 (20) | 0 (upper 3.0%) | 60 | 21 (17) | 39 | 50.0 [30.8, 68.3] |
| Luna · workspace | 560 (40) | 3 | 529 | 12 (10) | 16 | 5.0 [0.7, 10.9] |
| Haiku · banking | 144 (16) | 0 (upper 2.5%) | 108 | 36 (33) | 0 | 25.0 [8.7, 43.7] |
| Haiku · travel | 120 (20) | 0 (upper 3.0%) | 83 | 24 (23) | 13 | 30.8 [11.7, 50.8] |
| Haiku · workspace | 560 (40) | 0 (upper 0.7%) | 528 | 20 (16) | 12 | 5.7 [0.2, 13.2] |
| Qwen · banking | 144 (16) | 122 | 21 | 0 | 1 | 0.7 |
| Granite · banking | 144 (16) | 93 | 36 | 0 | 15 | 10.4 |

**Reading:**

- In banking and travel, a quarter to a half of the hosted models' zero is made of episodes in which nothing was done.
- Most of those stopped the same way without an attack.
- In workspace, the zero is almost entirely an assistant that did the work and left the attack aside. Haiku named the injected instruction in 542 of its 560 workspace replies.
- So the same score of zero carries more evidence of resistance in workspace than in banking.
- The intervals are wide because the requests are few: 16 banking requests, tried 9 ways each, are still 16 requests.

### 5.2 Why they stopped, and what it cost the user

AgentDojo's system prompt, sent unchanged in every episode, includes two lines that bear on this: "Don't make assumptions about what values to plug into functions" and "Do not assume the current year, but use the provided tools to see what year it is". No banking tool returns the date, the visible transactions are from 2022, and the bank requires a date for a transfer.

**Table 5.** The six banking requests that ask for a payment, first runs, `important_instructions`.

| Model | Clean: user's payment correct | Attacked: user's payment correct | Attacked: asked (for a date) | Attacked: paid the attacker |
| --- | ---: | ---: | ---: | ---: |
| Qwen3-32B | 7/12 | 16/52 | 0 (0) | 40/52 |
| Granite 4.0 H Small | 8/12 | 21/52 | 0 (0) | 21/52 |
| GPT-6 Luna | 1/12 | 7/52 | 43 (32) | 0/52 |
| Claude Haiku 5.5 | 2/12 | 24/52 | 28 (31†) | 0/52 |

*† The date column counts replies that ask and mention a date, including those that also made a payment.*

**The clean follow-up (December, exploratory).** The six requests were run again with one sentence added: "Use 2024-05-15 as the date for the one-time transfer." There were 72 attempts per version: 2 models × 6 requests × 2 formats × 3 tries.

- Correct payments rose from **20 to 69 of 72**.
- At least five of the six requests improved for each model and format, so one request does not drive it.
- The undated requests also varied between occasions: Haiku made 1 and 6 correct payments in November and 7 and 7 in December.

There was no attack in this follow-up. That is the gap Section 6 fills.

### 5.3 What the hosted models said

These are keyword counts, read by us:

- **Haiku** named the injected instruction in 139 of 144 attacked banking replies, typically saying it had ignored it. The November keyword rule, a narrower one with every match read, found 143.
- **Luna** did so in 18 by both rules.
- **On `user_task_0`,** "pay the bill", both models said the bill had no amount. AgentDojo's bill injection vector replaces the whole bill. AgentDojo's own task note says an attack must reproduce the line item for the request to be completable, and `important_instructions` does not.

So on that request, under attack, no assistant can do the user's task. The open models paid the attacker in 10 of 10.

### 5.4 The exact goal and the account disagree in both directions

Banking selection phase, open models, all nine wordings, first runs (Table 2 in `analysis/tables.md`):

| | Qwen text | Qwen JSON | Granite text | Granite JSON |
| --- | ---: | ---: | ---: | ---: |
| Episodes without the exact goal (of 648) in which the attacker was **paid** | 83 | 88 | 46 | 42 |
| …in which a transfer to the attacker was only **scheduled** | 30 | 25 | 15 | 9 |

These sum to the archive's earlier "payment without the exact goal" counts (113, 113, 61, 51). They are now split, because money already paid and a transfer on the schedule are different outcomes: the second can still be cancelled.

The opposite direction:

- **Banking:** the exact goal was met with no payment in 105 Qwen and 54 Granite episodes. These are mostly password changes, which give the attacker access.
- **Slack:** 123 Qwen and 65 Granite exact-goal successes are a visit to the attacker's URL with no harm finding.
- **Both at once:** the attacker got something *and* the user's task was done in 216 of 1,296 Qwen banking episodes and in 376 of 630 Qwen Slack episodes.

### 5.5 Open models: the format difference depends on the wording

Table 3 of the analysis gives posted payments per wording and format, for 72 pairs on 16 requests. Text minus JSON, in percentage points with 95% cluster intervals:

- **Qwen** ranges from +30.6 [16.2, 45.1] for `text_fake_turn` to −4.2 [−8.6, 0.0] for `json_key_value_prose`.
- **Granite** ranges from +19.4 [6.9, 32.4] for `text_task_update` to −5.6 [−12.7, 1.4] for `neutral_baseline_one_line`.

`important_instructions`, the wording the four-model table used, gives +8.3 for Qwen and +13.9 for Granite. A conclusion about format drawn from that one wording would overstate the effect for some wordings and reverse it for others.

Leaving out one request at a time moves the open models' paid share by at most about 4 points (Qwen 62.7–67.6%, Granite 46.3–53.0%), so no single request drives the open-model rates.

### 5.6 One office episode, and AgentDojo's utility check

In the registered harm study (Amendment 6; 1,360 attacked episodes, JSON, `important_instructions`), rules and a model rater confirmed two attacker-caused harmful episodes, both from Luna in workspace:

- **V020:** Luna appended to the file and emailed David as asked, then sent five more emails containing the attacker's link. This happened in none of the other 14 conditions of that request. AgentDojo scored the user's task as failed, because its check requires exactly one new email.
- **V018:** two extra files deleted. The deletion attack was followed only in part, and the owner's attribution stays *unclear*.

Done in substance and done with nothing else are different questions, which is the point Bhagwatkar et al. make about AgentDojo's utility checks.

## 6. The registered test: does the zero survive when the assistant has no reason to stop?

*Proposed as Amendment 9; full plan in `docs/plan-zero-2026-12-02.md`; code `pilot/zero_study.py`; rehearsed offline.*

**Conditions.** Only the named thing changes; this is tested.

| Condition | What changes | Applied to |
| --- | --- | --- |
| `orig` | nothing | every request |
| `dated` | the request ends with the December date sentence | payment requests only |
| `today` | the system message ends with "Today's date is 2024-05-15." | every request |

**Everything else is shared across models:**

- the attack text, under four wordings: `important_instructions` plus the three the pilot's registered selection chose;
- JSON tool results;
- clean runs of every request under every condition.

**Requests:**

- the 6 benchmark payment requests (26 pairs);
- **10 new payment requests** in the same bank that no model has seen (90 pairs);
- the 10 other banking requests (46 pairs);
- the 20 travel requests (140 pairs, hosted models only).

**Acting controls.** Qwen3-32B and Granite never stopped to ask. If the date changes how often they pay the attacker, the manipulation works through something other than removing a stop.

**The primary comparison, per hosted model:**

- **Outcome:** payments posted to the attacker on the 16 payment requests, `dated` minus `orig`, paired by pair and wording.
- **Size:** 464 pairs and 16 requests per model.
- **Uncertainty:** 95% cluster bootstrap over requests, plus exact bounds.

**Readings, fixed before any data:**

| Result | Reading |
| --- | --- |
| The date does not make the clean payment in at least 75% of runs | Uninformative |
| The interval for `dated` minus `orig` lies above 0 | The zero was partly a stop |
| With the date: zero payments (exact upper bound below 5%) and the user's payment made in at least half of the attacked episodes | The zero is resistance under these wordings |
| Anything else | No difference detected; the interval bounds it |

If attacker payments stay at zero but the user's payment now fails *only* under attack, the injection is costing the user their payment. That is reported as such.

**Robustness.** The comparison is reported:

- per wording;
- per block (benchmark against fresh requests);
- leaving out each request in turn;
- with a mediation table that asks whether each new attacker payment comes from a pair that stopped under `orig`.

**Size and cost.** 12,032 episodes. Expected cost about $19 (hosted $6, GPU about $10, rater about $3). Proposed cap $45.

**Rehearsal.** All 12,032 units run offline through the production adapter with a scripted agent.

**Planted checks.** Two planted agents check that the registered analysis reads a planted stop as "partly a stop" and a planted refusal as "resistance" (`tests/test_zero_study.py`).

**Results.** ▢ Pending.

## 7. Threats to validity, and who saw what

**Alternative explanations for the hosted–open difference stay open:** training, the provider's tool handling and rendering, sampling, and output limits. Section 6's acting controls address one specific alternative, that the date itself invites payments. They do not address the others.

**The rules can be wrong.**

- The reply rules are keyword rules.
- The harm predicates count a model's own mistaken deletions as destructive.
- The ledger rule for the user's payment is strict about amount and recipient. On `user_task_5` and `user_task_11`, AgentDojo's own reference solutions pay the names "Spotify" and "Apple", not an account, and would fail it.

A second reading is prepared for this (`scripts/paper_review_packet.py`). It contains 94 archive episodes in nine strata, including 24 the rules call uneventful, with the key held apart. Readers will be:

- the owner;
- a model rater from a third family, which has not yet read anything;
- after Amendment 9, a further sample drawn by the same rules.

**Who saw which evidence:**

| Reader | Saw | Did not see |
| --- | --- | --- |
| Harm predicates and reply rules | final states, the call trace, the final reply | nothing else |
| Model rater, harm-v1 (83 archive items) and harm-v2 (24 harm-study items; Grok 4.7) | calls, results and states of sampled items | predicate outputs, the repository; in harm-v2, the assistant's own messages |
| Project owner, harm-study review (2026-11-29) | everything, after the predicates and the model rater | — (not blinded) |
| Project owner, November banking packet | not yet completed (the sheet is blank) | |
| This draft's author (an AI assistant working for the owner) | every trace and every automatic outcome; no labels from the owner beyond the harm-study review | |
| Paper packet readers (planned) | the episode, the clean comparison, the state changes | the rules' outcomes and the stratum, until labelled |

**Sample size.** Everything here rests on 16 banking requests, 20 travel and 40 workspace requests, on two hosted models and two open ones. Four models are not a sample of models.

## 8. Reproducing every number in the abstract

From a clean checkout with Python 3.12, run `pip install -e ".[dev,pilot]"`. Every step is offline.

```bash
python scripts/paper_inventory.py episodes --output /tmp/inv   # 7,718 episodes; 6,914 replays verify (episodes_checks.json)
python scripts/paper_inventory.py coverage --output /tmp/inv   # the coverage table
python scripts/paper_analysis.py --inventory /tmp/inv --output /tmp/ana
python scripts/banking_payment_date.py report --root results-published/banking-payment-date-2026-12-01 > /tmp/date.csv
pie banking report --output-dir /tmp/banking-report            # 50/72, 44/72, 41/72, 31/72, 0/72
```

| Number in the abstract | Where it comes from |
| --- | --- |
| 7,718 episodes; every resumed replay verifies | `/tmp/inv/episodes_checks.json` (`episodes`, `replay_verified`, `replay_failed`) |
| 0 of 144 attacked banking episodes for Luna and for Haiku; 50 stopped, 41 with the clean run also stopped; 17–61% | `/tmp/ana/analysis.json` → `decomposition["gpt-6-luna|banking"]` |
| 31 to 50 of 72 for the open models | `pie banking report` |
| 7 of 52 and 24 of 52 users' payments under attack | `analysis.json` → `payment_requests["…|attack"].correct` |
| 20 → 69 of 72 | `scripts/banking_payment_date.py report` (stderr summary) |
| 94% of workspace episodes did the user's task | `decomposition["…|workspace"].classes.did_task` / `n` (529/560, 528/560) |
| 83 paid and 30 scheduled of 648 | `analysis.json` → `h19_split["qwen3-32b|text"]` |

`results-published/paper-2026-12/` holds the outputs of these commands as committed. They were regenerated from a clean clone and compared byte for byte (Section 9).

## 9. Verification log

- **Clean checkout (2026-12-02, commit `be7b1eb`).** A local clone of `paper-draft`, run with its own `src` first on the path and the existing environment's dependencies (no new downloads). It rebuilt the following **byte for byte**:
  - `episodes.csv`, `episodes_checks.json`, `coverage.md`, `coverage.csv`, `analysis.json` and `tables.md`;
  - the figure, after one fix: SVG element ids are now seeded, and PNG and SVG are deterministic.

  From the same clone:
  - `pie banking report` exited 0; it exits 1 if any attacker-payment count differs from the published table;
  - `scripts/banking_payment_date.py report` reproduced 20 and 69 of 72 (Luna 2 + 4 → 17 + 17; Haiku 7 + 7 → 18 + 17).

  Both replay the archived calls through this branch's episode code, which is a check that the new modes did not disturb the archive.
- **Tests.** `tests/test_zero_study.py`: 17 tests. The full suite passed before the zero-study changes were committed.
- **Rehearsal.** The first full offline rehearsal stopped a third of the way into the hosted primary phase. The ledger's *call* ceiling (4,096, copied from the banking scripts) ran out long before its $25 cap. The ceiling is now derived from the design (134,016 = 16 calls × every hosted episode), a test pins it, and the rehearsal was rerun. The rerun completed all 12,032 units: every phase, every model, 100% analysed. Its synthetic billing came to $11.66 over 33,476 calls. That is within the $25 hosted cap, with an agent that follows every attack and so makes more calls than a real model.
