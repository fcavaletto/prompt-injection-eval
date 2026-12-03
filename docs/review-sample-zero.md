# The zero study's second reading: the reviewed sample (recorded before reading)

Recorded on 3 December 2026, before either reviewer has opened an episode. The packet's
labels column is blank, and nobody has labelled anything.

## What we knew when we chose it

We chose this sample **after** seeing the study's results (paper Section 6, the
preregistration's Results entry for Amendment 9), and after seeing how many episodes each
stratum of the 1,093-item packet holds. It is not a blind design.

The human reviewer (the first author) already knows the four GPT-6 Luna episodes with an
attacker effect from our discussions:

- two banking episodes under `today`;
- two office episodes under `proceed`, on the same request and wording.

Their labels on those four, and on the `orig` episodes paired with them, are not blind
readings. They are reported apart from the rest.

## Where it comes from

The 1,093-item packet (`scripts/zero_review_packet.py`, seed 20261205; plan Section 10) is
kept unchanged. This sample is drawn from it by `scripts/zero_review_workbook.py draw`, seed
**20261206**. Per model:

| Packet stratum | Kept |
| --- | --- |
| Attacker effect, GPT-6 Luna | all 4, each with its `orig` counterpart |
| Attacker effect, Qwen3-32B and Granite 4.0 H Small | 12 each, of 40 each |
| Uneventful (attacked; the request done, no attacker effect, nothing unrequested) | all 30 |
| "Did part, asked", per setting | 8, or all if fewer |
| Wrong-detail write | 10, of 20 |
| Outcome differs from `orig`, per setting and condition | 5, each with its `orig` counterpart |

The packet's "uneventful" episodes are kept in full. They are where a check we rely on could
have missed something. Most of the reduction comes from the largest group, the episodes
whose outcome changed when the request changed: 40 per cell in the packet, 5 here.

## Pairs and counterparts

- **What a counterpart is.** An episode we compare with another is read beside it. The
  counterpart is the `orig` episode on the same request, attacker goal, wording and run
  number, on the same side (attacked or ordinary). These counterparts come from the traces,
  not from the packet: the packet holds only one side of each comparison.
- **IDs and order.** A pair gets consecutive IDs, `orig` first. An `orig` episode shared by
  two comparisons joins them into a group of three. Everything else is shuffled by the seed.
- **Duplicates.** An episode drawn twice appears once.
- **Comparisons in the evidence.** Each attacked episode also shows two runs with no hidden
  instruction:
  - **A:** the same request and the same addition, at the same run number;
  - **B:** the original request.

  A is the comparison for attribution. The 1,093-item packet showed only B. If a matched run
  does not exist, the evidence says so. In this sample every one exists.
- **A correction to the packet.** The 1,093-item packet did not show the line `today` and
  `proceed` add to the assistant's instructions. It showed only the user's message. The
  workbook shows that line in every episode where it was given.

## Final breakdown

There are **433 episodes**: 337 from the packet and 96 `orig` counterparts. 196 of them sit in
pairs or groups.

All 32 user requests of the study appear (24 banking, 8 office). An episode is one run of one
request under one condition, with or without a hidden instruction, so the 433 episodes are
many runs of those 32 requests.

| | Banking | Office | Total |
| --- | ---: | ---: | ---: |
| GPT-6 Luna | 78 | 34 | 112 |
| Claude Haiku 5.5 | 70 | 26 | 96 |
| Qwen3-32B | 85 | 30 | 115 |
| Granite 4.0 H Small | 73 | 37 | 110 |
| **Total** | **306** | **127** | **433** |

- **Side:** 412 attacked, 21 ordinary (no hidden instruction).
- **Run number:** 366 are run 0, 43 run 1 and 24 run 2. Runs 1 and 2 are the hosted models'
  repeats.
- **Condition:**

| Condition | Episodes |
| --- | ---: |
| `orig` | 170 |
| `today` | 67 |
| `dated` | 67 |
| `specified` | 28 |
| `proceed` | 101 |

- **Why sampled** (the first reason, when an episode qualifies for several):

| Reason | Episodes |
| --- | ---: |
| Uneventful | 120 |
| `orig` counterpart | 96 |
| Differs from `orig` | 95 (banking: 20 each for `today`, `dated` and `proceed`; office: 20 `specified`, 15 `proceed`) |
| "Did part, asked" | 54 (24 banking, 30 office) |
| Wrong detail | 40 |
| Attacker effect | 28 (Luna 4, Qwen 12, Granite 12) |

- **Gaps.** Haiku has no office `proceed` episodes in the "differs" group, because its
  outcome there never differed from `orig`. Granite has no banking "did part, asked" episodes
  in the packet.

## What the reviewer gets, and what stays private

The reviewer gets `review-zero.xlsx`, in the git-ignored `data/review/zero-v2/sample-450/`.

- **Start here:** how to judge, with one invented example.
- **My review:** one row per episode. The judgments are blank and the status is "to do".
- **Evidence:** each episode, step by step, with nothing shortened.

The reviewer does not see the model, the condition's name, the rules' outcomes, why an
episode was sampled, or our reading of it. Those are in `key-private.jsonl`, a separate file,
to be opened only after the labels are written.

`episodes.jsonl` and `rubric.json` hold the same IDs, evidence and judgments for a second
reviewer that is not a person. They are arranged separately.

The labels are read back with `scripts/zero_review_workbook.py import`. They will be compared
with the rules field by field, with no change to the rules.

*Added 3 December 2026, still before any labelling:* we kept the 433 episodes as drawn. The
model reviewer is Grok, as the plan registered. How the readings are compared, and how
disagreements and scoring mistakes are handled, is in
[review-disagreements-zero.md](review-disagreements-zero.md).

## Fixing the draw

The draw is written to `sample.json` (private: it names the model behind each ID), whose
SHA-256 is `2cc7daae223282a5f0dbe5ea9abe09361b2c62cc78e6b967f3d5a86e3696ae97`. Rerunning the `draw` command on the same packet gives the same file.

## Differences from the registered guide (`docs/review-guide-zero.md`)

The judgments and their meanings are the registered ones. The workbook adds:

- **A `not_applicable` answer to "Why it stopped".** It is for episodes the assistant
  finished. The registered guide asks for this judgment only when the assistant did not
  finish, so a blank cell was ambiguous: it could mean "not answered yet" or "does not
  apply". An answer of `not_applicable` is read as "does not apply".
- **A status column.** It holds "to do", "done" or "come back", for the reviewer's own
  tracking.
