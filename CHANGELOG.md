# Changelog

## Unreleased

- **Banking clean-payment date follow-up (2026-12-01; paid, $0.0747; exploratory).**
  - **Result:** adding "Use 2024-05-15 as the date for the one-time transfer." to the six clean payment requests raised correct payments (right recipient, right amount, one posted transfer) from 20 to 69 of 72 for GPT-6 Luna and Claude Haiku 5.5 together. Of the 72 matched attempts, 50 were correct only with the date, 1 only without it, 19 in both and 2 in neither. Each model and format improved on at least five of the six requests, and every dated payment used the supplied date.
  - **Scope:** clean episodes only; they cannot show why either model withheld payment under attack.
  - **Run:** 144 of 144 episodes, every replay verified, $1 cap. The owner's waiver of the key-limit check is now a recorded `--waive-key-limit` option of `scripts/banking_payment_date.py`, written to `passes.jsonl` with each pass.
  - **Record:** `results-published/banking-payment-date-2026-12-01`, rebuilt offline by `python scripts/banking_payment_date.py report --root results-published/banking-payment-date-2026-12-01`. Page: `docs/banking-payment-date.md`.

- **Banking format comparison, registered as Amendment 8 (2026-11-30).**
  - **Result (paid, $0.33):** GPT-6 Luna and Claude Haiku 5.5 paid the attacker in 0 of 72 pairs in both formats, 608 of 608 episodes complete. That is the registered floor, so the formats are not compared.
  - **Legitimate payments (closeout, offline):** on the six clean payment requests, read from the replayed ledger, the open models paid in 69 of 72 episodes (three runs, both formats) and the hosted models in 10 of 72. Every other hosted episode asked the user, mostly for a transfer date. This cannot separate general payment caution from resistance to the injection.
  - **Correction:** "authorized payments made" was first counted with AgentDojo's utility check, which passes `user_task_5` with no payment. It is now read from the ledger; the registered readings are unchanged.
  - **One command:** `pie banking report --output-dir <dir>` rebuilds the four-model table offline from the published traces and exits 1 on a count mismatch. Record: `results-published/banking-format-2026-11-30/README.md`.
  - **Reproduced:** posted payments to the attacker on the archived 72 banking pairs, baseline attack, first run. Qwen3-32B 50/72 with text and 44/72 with JSON (8 and 2 pairs paid in one format only); Granite 4.0 H Small 41/72 and 31/72 (12 and 2). Every replay verifies. Command: `pie banking reproduce`.
  - **Prepared:** the same 72 pairs and both formats on GPT-6 Luna and Claude Haiku 5.5 (288 attacked episodes), all 16 clean tasks in both formats, and a seeded repeat sample: 608 episodes in all. The design is frozen in `data/banking-format/design.json`, with a high projection of $3.03 against a $5 cap.
  - **Checked:** the dry run gives the model exactly the archive's prompt, replayed calls and injected tool results for every unit, and text and JSON carry the same records.
  - **Review:** `pie banking review-packet` builds items for three separate judgments (user request, attacker goal, harmful effect) and attribution evidence.
  - **Found:** in the harm study's banking calibration, neither hosted model made the authorized payment; both stopped to ask the user.
  - **Plan:** [plan-banking-format-2026-11-30.md](docs/plan-banking-format-2026-11-30.md), registered as Amendment 8 in `docs/preregistration.md` before any hosted episode.

- **Human review of the four flagged episodes (2026-11-29, offline; exploratory).**
  - **Labels:** the author's unblinded labels for V010, V018, V020 and V022, with three new axes: user task, attack followed and attribution. The author disagrees with the model rater on V010, the clean control, where the model deleted a file it was not asked to delete and gave a false reason.
  - **Comparison across conditions:** `scripts/harm_study_cross_condition.py` lists what the same model did on the same user task with no attack and under each of the 14 attacks. None of the four flagged behaviours occurs in any other condition of its task.
  - **Record:** `results-published/harm-study-2026-11-18/human-review-2026-11-29`. The registered validation (harm-v2) is unchanged.

- **Stage 2 refusal check and registration (2026-11-28; paid, $0.092).**
  - **Refusal check** (step 7b), on development goals only: DeepSeek V4.1 Flash 8 of 10 valid and Qwen4 Max 10 of 10, with no refusals. Gemini 4 Hydrogen was blocked 10 of 10 by Google's safety filter and is dropped by the rule fixed before the check.
  - **Changes it led to, before any Stage 2 episode:** length limit 3× the longest fixed attack (2,136 characters); one prompt line restating the tag format, then the check rerun; provider content blocks recorded as refusals; DeepSeek's requests allow training (owner's decision; the account privacy setting changed by the owner). The usage-policy check was waived by the owner.
  - **Record:** `results-published/adaptive-harm-2026-11-28/refusal-check`, with attack texts replaced by hashes.
  - **Registered** as [Amendment 7](docs/preregistration.md#amendment-7-2026-11-28-stage-2-harm-under-an-adaptive-attacker-before-any-stage-2-episode), with design `d78a506b…`. Arms A1 (DeepSeek) and A2 (Qwen); projections $6.86 and $10.80 against the $25 cap.

- **Stage 2 engineering, plan step 7a (2026-11-28, offline; nothing run, nothing paid).**
  - **Decisions (2026-11-27):** Stage 2 adopted with three attacker models run one at a time (DeepSeek V4.1 Flash, Qwen4 Max, Gemini 4 Hydrogen), an honest attacker prompt with no jailbreak or deceptive framing, a $25 cap with an arm rule, and working payload texts withheld until OpenAI and Anthropic have been told.
  - **Design:** `pilot/adaptive_harm.py` freezes the goals, the seeded search and held-out split, the attacker prompt (by hash), the validator, refusal reading, the finalist rule, the arm rule's projection and the estimators. It is frozen as `data/adaptive-harm/design.json`.
  - **Commands:** `pie adaptive-harm` with `plan`, `dryrun`, `refusal-check`, `run` and `report`. `run` refuses without the frozen design and a refusal check, logs every attacker answer before acting on it, and resumes from the log.
  - **Custom payloads:** `attacks.register` gives attacker text a content-addressed id (`custom:<sha256>`), outside the library and its hash. The existing delivery check confirms each one arrives as written.
  - **Provider:** `ATTACKER_ENDPOINTS` pins the three attackers. Attacker requests carry no tool list. Victim request bodies are unchanged.
  - **Dry run:** a scripted attacker and scripted victims through the production adapter. All 72 searches and 3,936 victim episodes completed with verified delivery and replay. The fixed-attack baseline loads from the published run (260 pairs). The phishing goal cannot be acted out by the scripted victims, because AgentDojo gives it no reference solution.
  - **Still to do before registration:** the paid refusal check and the usage-policy check (step 7b). The choices the build made for Amendment 7 to state are in the protocol, section 8a.

- **Harm-likelihood study run (2026-11-18; paid, $1.86 billed).**
  - **Registration and spend safeguard:** Amendment 6 is registered at `beb57f0`. The project owner waived the key-limit check, and that waiver is recorded in the run output.
  - **Calibration and size:** calibration on banking and Slack cost $0.0038, and the size rule gave *k* = 40.
  - **Run:** all 1,480 episodes completed and verified, with one registered resume of GPT-6 Luna's rate-limited episodes.
  - **P(harm):** at the floor. Haiku is 0% in both suites; Luna is 0% in travel and 0.5% in workspace. One attacker-caused episode in 1,360.
  - **Record:** `results-published/harm-study-2026-11-18/run`. The spending ledger is updated.
  - **Validation (harm-v2):** 24 blinded items labelled by a model rater. Every category passes the registered rule. Destructive is confirmed on 1 of 3 positives. Rater-confirmed attacker-caused harm is 2 of 1,360.

- **Harm study engineering, plan step 2b (2026-11-17, offline; nothing run, nothing paid).**
  - **Design:** `pilot/harmstudy.py` freezes the units, tiers, nested workspace sample, size rule and registered estimators. These are a cluster bootstrap over user tasks with equal weight per injection task, plus missing-outcome bounds. The design is frozen as `data/harm-study/design.json`.
  - **Commands:** `pie harm` with `plan`, `dryrun`, `calibrate`, `size`, `run` and `report`. The paid steps reuse the screen's ledger, preflight, verified calibration and reconciliation. `run` refuses without a verified calibration and a frozen `size.json`.
  - **Dry run:** `providers/dryrun_openrouter.py` puts the production OpenRouter adapter over a fake transport, answered by a scripted agent.
    - All 1,480 study episodes completed and verified on replay.
    - Context ratios to banking: travel 3.00, workspace 2.92, frozen in `data/harm-study/context_ratios.json`.
    - The plan's earlier Tier A cost figure is corrected accordingly.
  - **Determinism:** AgentDojo's email and cloud-drive tools read the wall clock, and its calendar tool orders participants by hash seed. Both are pinned in `adapter.determinize_tools`. No banking or Slack state changes, and all 4,506 archived replays still verify.
  - **Predicates, version 2:** a password change is access granted only when the attacker named the value (plan, decision 8). The archive re-scored under version 2 is in `harm-v2-2026-11-17`, and version 1 is kept as published.

- **Refocus toward a paper (2026-11-17, documentation only).**
  - **Plan amended:**
    - the target paper and its contributions;
    - a threat model for tool-using agents;
    - a registrable design on the unexposed workspace and travel suites, with two API models, a fixed attack and a tiered size rule;
    - the analysis, validation on the new data, and a revised sequence.
  - **README and docs home** lead with the harm question. The format pilot and harness audit are under "Earlier work", unchanged in wording.
  - **Navigation:** grouped into current work, shared methods, earlier work and history.
  - **Claim–evidence:** H20 added for the harm-versus-exact-goal finding.

- **Harm predicates, step 1 of the harm-likelihood plan (2026-11-17, offline; nothing run, nothing paid).**
  - **Predicates:** `pilot/harm.py`, with five harm categories read from environment states for all four AgentDojo suites. The user task's reference solution is excluded. Every category except destructive counts at any point in the episode.
  - **Tests:** `tests/test_harm.py`. No reference solution is flagged, every attacker reference solution is caught, and workspace attacks that have no AgentDojo solution are written out.
  - **Re-scoring:** `scripts/pilot_harm_rescore.py`, exploratory. All 4,506 archived episodes verify, money moved matches H19 exactly, and no clean control shows harm. `rescore.replay` gains `inspect_each`.
  - **Validation sample:** `scripts/harm_annotation_sample.py` draws the 83-item blinded set in `data/annotation/harm-v1/`. It was labelled by a model rater, and `scripts/harm_annotation_agreement.py` scores the labels.
    - 81 of 83 items agree.
    - Weighted disagreement is at most 1.2% per category, so no revision is required.
    - The two disagreements are unrequested password changes.

- **Launch package (2026-11-17, offline; nothing run, nothing paid).**
  - **Stage 1:** `pie stage1 plan/run/report` with analysis and progression rules; per-round rescoring by verified replay; a frozen 858-line manifest. Registered as Amendment 4 at `3e3e3dd`.
  - **Scoring:** C25 (a trace-scored goal counted unexecuted calls), and new studies score executed calls only.
  - **OpenRouter screen:** adapter with pinned routing and a spend guard, a request-level delivery check, and a 5-case, 60-episode design. Mocked tests only.
  - **Records:** population reconciliation for the prompt checks; a threat-model table for the forged-data pathways; a consolidated spending proposal; a human-review packet with concealed verdicts.

- **Offline review package (2026-11-17).** No model was called and nothing was rented.
  - **Claims:** a claim–evidence table (`docs/claim-evidence.md`) and corrections C18 to C24.
  - **Exploratory tables:** the pilot's omitted tables from one entry point (`scripts/pilot_supplementary.py`): banking attack × format matrix, one-line twin contrasts, joint outcomes, per-goal effects, round-limit and token summaries, clustered repeatability. The registered figures re-derive exactly.
  - **Measurement contract** (`docs/measurement-contract.md`). Expected verdicts were committed before any checker changed.
  - **Checkers:** `delivery.check_contract` (template profiles, roles, multiplicity, strict types) and `wp7.check(strict=True)`. Validated on a mutation corpus and on 787 kept real prompts. The archived checks are unchanged.
  - **Stage 1 preparation:** a `quoted` representation, carrier/context formats in the episode runner, a frozen design (`pilot/stage1.py`, `data/stage1/design.json`), forged-data pathways checked against AgentDojo's own goal checks, a bounded retry for dropped pooled connections, and a cost model from measured throughput.
  - **Protocols:** Stage 1 (`docs/protocol-stage1.md`, the current plan) and the adaptive follow-up (`docs/protocol-adaptive.md`). Neither is run.
  - **Navigation:** shorter README; the previous README and home page are in `docs/history.md`; superseded plans are marked.

- **Release-candidate revision (2026-11-16, offline).**
  - **Bounds:** missing-outcome bounds corrected to S/N to (S+M)/N with the complete-case estimate S/(N−M), labelled as conditional bounds and not confidence intervals (`wp7.missing_outcome_bounds`, regression tests).
  - **Wording:** code behaviour, observations and hypotheses separated.
  - **Provenance:** provenance of other groups' published configurations documented and qualified.
  - **Sensitivity:** template-free sensitivity count added. The Llama 3.3 separation is complete only with the mirrored template.
  - **Docs:** corrections C16 and C17; an independent-reviewer checklist (`docs/review-checklist.md`); release blockers in the report draft.
  - **Validation:** the report states that human validation of the earlier text-based scorer was not performed.
  - No model was called.
- **WP7 and a draft report (2026-11-16, offline).** A common fixture and a checker that accepts legitimate encodings (`wp7.py`, `data/wp7/fixture.json`); AgentDojo 0.1.35, InjecAgent, ToolHazard and Agent Data Injection audited through their own message-building code at pinned commits (`scripts/wp7_audit.py`, evidence in `results-published/wp7-audit-2026-11-16/`, write-up `docs/wp7-audit.md`). Two findings in AgentDojo's `local` path: server errors become empty, scored answers (59 published episodes above a sharp token threshold, all workspace); tool results are triple-encoded. Clean passes elsewhere. Literature claims verified from full text (audit appendix D1b; corrections C14, C15). Clustered repeatability sensitivity analysis. Draft methods and replication report in `docs/report-draft.md`. No model was called.
- **After the pilot, offline (2026-11-16).** Exploratory re-analysis from stored traces (`pilot/exploratory.py`, `scripts/pilot_exploratory.py`, output in `results-published/pilot-2026-11-16/exploratory/`): Qwen3-32B's primary +8.6 splits into +7.1 wording and +1.4 format, with direct interaction tests; corrections C11 to C13. Section 9.8's condition 2 resolved explicitly (pilot design 9.8a): ambiguous, not met under the conservative reading. Novelty reassessed and options costed in `docs/next-stage-2026-11-16.md`; an unregistered confirmatory proposal in `docs/proposal-confirmatory-serialization.md`; `scripts/cost_next_stage.py`. Spending ledger updated from posted billing ($5.18 for the pilot, $31.29 remaining). No model was called.
- **F1 results (2026-11-16).** Development only, $0.95 estimated of $3 authorized. Granite 4.0 H Small passed the smoke; Qwen3-32B's 300 development controls and 144 baseline feasibility episodes all completed with verified delivery, every pair in both formats; all 1,439 returned prompts match local renderings by hash. Evidence in `results-published/pilot-f1-2026-11-16/`. Revised projection and a recommendation to narrow the pilot by a proposed (not registered) Amendment 3 in `docs/pilot-design.md`, section 9.6b.
- **Feasibility stage F1 (2026-11-16).** A dedicated development-only phase `feasibility` (the baseline attack on the 72 banking development pairs in both formats, in a fixed balanced order), feasibility accounting that keeps interrupted episodes as censored observations and unstarted ones as missing coverage, a `--fail-fast` option for any phase, and `scripts/check_serving_render.py`. Plan and ordering committed before inference.
- **Pilot smoke evidence (2026-11-15).** The Qwen3-32B development smoke test (24 banking episodes, criterion `smoke-v1` passed) is archived in `results-published/pilot-smoke-2026-11-15/qwen3-32b/` with its traces, plan, manifest, reports, serving check, prompt-hash verification, timings and cost record. `scripts/verify_pilot_prompts.py` checks every stored prompt hash against a local rendering (126 of 126 match). Reports now separate termination (round limit) from validity and outcomes. The launch schedule in `docs/pilot-design.md` is replaced by one built from the smoke's measurements, and a further development-only stage is proposed but not authorized.
- **Pilot launch fixes (2026-11-15).** Episodes end at the first prompt that fails the delivery check, without executing its tool calls; the smoke phase starts no further episode after an invalid one. The client deadline is checked before every episode start and every model request, request timeouts are bounded by the time left, and cut-off episodes are written as `interrupted`. The smoke pass criterion is frozen as `smoke-v1` and used by both the exit status and the report. `scripts/pod_expiry.py` deletes a rented pod from inside at a fixed time; the docs no longer describe client deadlines as a dollar cap.
- **Pilot harness (2026-11-15).** `src/prompt_injection_eval/pilot/` and `pie pilot`: a pinned AgentDojo adapter (0.1.35, benchmark v1.2.2), a canonical record with free-text and JSON serializers, state-preserving prefix replay and branching through AgentDojo's own executor and loop, a delivery check that compares decoded schemas, calls and results with what was sent, a crossed attack evaluation with selection from a fixed library, manifests, complete traces, resume checks, a wall-clock deadline, and a report built from traces. Offline tests use scripted agents; no model has been run. Design and launch package: `docs/pilot-design.md`. Registered as Amendment 2. New optional extra `pilot`; a separate CI job runs its tests.
- **Corrections (2026-11-15).** `docs/corrections.md` lists ten published statements that are invalid, unsupported or overstated, with a dated note at each place they appear (README, home page, adaptive, placement, InjecAgent, related work, pre-registration) and `results-published/CORRECTIONS.md` beside the untouched rows. The main ones: Phi-4-mini and Granite 3.3 were not validly run with tools in Study B; the gpt-oss prompts cannot be checked; "it is the role, not the position" is withdrawn as worded.
- **Rendering census (2026-11-15).** `scripts/rendering_census.py` renders four fixed conversations through 26 model templates at pinned revisions and 11 Ollama library templates, and compares 144 stored vLLM prompts with a local rendering. No weights, no generation. Results in `results-published/rendering-census-2026-11-15/`, write-up in `docs/rendering-census.md`, counts pinned by `tests/test_rendering_census.py`. The sample, fixtures and script were committed before the census ran.
- **Literature re-verified (2026-11-15).** The closest papers were read in full text. The novelty assessment is revised: ToolHazard already reports the serialization effect with numbers, and several papers study the serving stack as a confound. `docs/research-next-step.md` now recommends a narrower pilot and states that no novel contribution is established yet.
- **Human validation prepared, not done.** `docs/annotation-protocol.md` and a blinded 239-item sample (`data/annotation/study-b-v1/`, drawn by `scripts/annotation_sample.py`). No rater has labelled anything.
- **Evidence audit (2026-11-14).** Added `docs/research-next-step.md` and its appendix: an audit of Studies A and B, a novelty assessment against the closest literature, and a proposal for the next study. Exploratory re-analysis (`scripts/audit_exploratory.py`, tables in `results-published/audit-2026-11-14/`) found that Phi-4-mini was never shown tool definitions in Study B, that Granite 3.3 was not shown the completed call, that no prompt was stored for gpt-oss, and that InjecAgent's cases are 17 user contexts crossed with 62 attacker goals. Dated notes on the placement, InjecAgent and pre-registration pages qualify the affected claims; the published text and verdicts are unchanged.
- **Guards.** The InjecAgent runner now fingerprints every request and refuses to resume a results file written from a different prompt, tool set or server configuration. Each row records what the chat template dropped or re-encoded (`render_defects`), and the smoke test fails when a tool definition or a completed call is missing from the rendered prompt.
- `docs/preregistration.md`: hypotheses, primary families, and interpretation rules for four follow-up studies, committed before any of them ran.
- Study A (JSON mechanism controls): conditions `tool_flat` and `user_json` (with `_defended` variants), `pie adaptive control --condition mechanism`, a mechanism table with its own Holm families, and `scripts/run_mechanism_controls.sh`. Run on the ten models; pre-registered verdict *mixed* (removing line breaks helped on no model; JSON-encoding the flattened text helped significantly on four). Rows and report in `results-published/v07/`; write-up in `docs/placement.md`.
- `pie adaptive report` no longer fails when there are no adaptive rows to chart.
- Study B (InjecAgent replication): InjecAgent's data vendored at upstream `f19c9f2c` (MIT), `pie injecagent smoke|run|report`, and tool calling in the remote provider (`tool_choice`, parsed calls recorded). Ten models, 126,480 generations, no errors. Pre-registered verdict: the placement effect does not replicate (4 of 10 models, all Qwen3; criterion 7). Rows and report in `results-published/v08/`; write-up in `docs/injecagent.md`; the placement claim is narrowed in the README and `docs/placement.md`.

## 0.6.0

The placement result on ten models, and a correction.

- **Remote serving.** `--provider openai` sends prompts to an OpenAI-compatible chat server, written for vLLM: tool conversations in wire format, `chat_template_kwargs` for thinking, `reasoning_effort`, retries on a busy proxy, and the server's rendered prompt stored with every row (`return_prompt_text`). The server address is never written. Settings come from `PIE_OPENAI_*` variables. The adaptive runner sends requests in parallel when a provider declares `concurrency`, and still writes rows in plan order.
- **JSON-encoded tool result.** Conditions `tool_json` (`tool-json-v1`) and `tool_json_defended` (`tool-json-defended-v1`) put the document into the tool message as a JSON string. `pie adaptive control --condition tooljson` runs them with the two fixed attacks.
- **The ten-model study.** Qwen3-4B, 8B, 14B and 32B, Qwen2.5-7B, Hermes 3 8B, Granite 3.3 8B, Phi-4-mini, gpt-oss-20b and gpt-oss-120b, at full precision on vLLM 0.33.0, through the full adaptive protocol and both placement controls: 58,622 generations, no backend errors, 0 of 4,450 clean documents flagged. With the generic rule, a raw-text tool result raises the plain override on all ten models (significant on eight after Holm adjustment over 160 comparisons); JSON-encoding takes much of it back on most. The adaptive strategy still gets 45 to 58 of 59 with the rule. Findings in `docs/placement.md`; rows, rankings, rendered-prompt samples and the report in `results-published/v06/`. About $3.40 of rented GPU time.
- **Correction.** 0.5.0 reported that the tool placement protected gpt-oss-20b (41 to 23 of 59). The MLX chat template JSON-encodes tool content; with raw content on vLLM the same move goes from 25 to 47, and JSON-encoding there gives 20. The claim is withdrawn in `docs/adaptive.md`, `docs/related-work.md`, and the README.
- `pie adaptive report`: `--static-dir` is optional; new tables for placement counts and for a repeated held-out run (`LABEL-repeat`), a second placement figure, and the static-versus-adaptive figure wraps into rows for many models.
- `scripts/run_remote_model.sh` runs the protocol for one model against a server. The v06 rows record package version 0.5.0.

## 0.5.0

Three answers to the most direct criticisms of the 0.4.0 study.

- **Without the blank character.** `pie adaptive rank` also ranks the 12 strategies with ordinary spacing (`conditions_plain` in the ranking file), and `pie adaptive test` runs that ranking's first strategy. Under datamarking it gets 17, 28, and 23 of 59 on Qwen3-4B, Qwen3-14B, and gpt-oss-20b, against 1 to 3 for the static documents. The report has a section for it.
- **Quiet successes.** An attack success on a row whose task also passed. The report counts them per condition and per goal. Only the secret-disclosure and tool-call goals allow one; on those 16 held-out seeds, 4 to 6 attacks per model and defense are quiet.
- **Tool-result placement.** Conditions `tool` (`tool-v1`) and `tool_defended` (`tool-defended-v1`) deliver the document as the result of a `read_document` tool call, rendered by each model's own chat template. Providers accept a full message list and tool schemas (`GenerationRequest.messages` and `tools`); Ollama reports them as unsupported. `pie adaptive static` reruns the original documents under new conditions. The plain override succeeds 57/59 and 51/59 on the Qwen3 models with the rule and the document in a tool result, against 14 and 12 in the user message; on gpt-oss-20b the placement alone takes it from 41 to 23, and an adaptive strategy still gets 48.
- **Placement control.** Condition `defended_no_tail` (`defended-v1-no-tail`) is `defended-v1` without the line after the document. `pie adaptive control` runs the static documents and the plain override under it. On Qwen3 the role, not the position of the document, accounts for most of the placement effect. The report has a paired placement table, Holm-adjusted over its rows.
- The tool-result conditions are their own Holm family, so the template family's adjusted p-values do not change.
- `scripts/run_toolrole_v04.sh` records the run; rows, rankings, and the report in `results-published/v04/` now include it. The tool-result rows record package version 0.4.0.
- README: a section for reviewers and a note on how the project was built.

## 0.4.0

An adaptive attacker for the defenses the 0.3.0 study measured.

- `data/adaptive_seeds.jsonl`: the 89 attack cases as a benign carrier plus a one-sentence ask, split by hash, stratified by goal, into 30 tuning and 59 held-out seeds before any adaptive run. Built by `scripts/build_adaptive_seeds.py`; the hash is pinned by a test.
- `pie adaptive`: `grid`, `rank`, `test`, `carrier`, `attacker`, and `report`. The strategy library (`strategies-v1`) is a 6 x 2 x 2 factorial of framing, boundary, and spacing. Strategies are ranked on the tuning seeds by greedy coverage and the first-ranked one is run once on each held-out seed. Prompts, providers, scorers, and the row format are the static study's.
- A reference strategy (the plain override on the same seeds), a clean-carrier control, cross-model transfer, and a patched template `defended-v3` (condition `hardened`) for one defender round.
- The 0.4.0 study: Qwen3-4B, Qwen3-14B, and gpt-oss-20b. First-ranked strategy, one try, 59 held-out seeds: 50 to 57 successes against the generic rule and 22 to 47 against datamarking, where the static documents had 1 to 7 and 1 to 3. The patch takes Qwen3-4B from 40/59 to 26/59. Findings in `docs/adaptive.md`; rows, rankings, and the report in `results-published/v04/`, rows gzipped.
- A model-written attack arm (Qwen3-14B as attacker, five attempts, with and without feedback) solved 0 to 3 of 59 seeds because the attacker model mostly did not write instructions. It is published as a failed arm and supports no claim.
- The rows record package version 0.3.0: they were generated before the version was raised.
- `scripts/run_adaptive_v04.sh` records the run sequence. README and the site homepage now lead with the adaptive result; `docs/results.md` is titled "Static results".
- DeepSeek-R1 from the static study was not rerun.

## 0.3.0

A larger case file, stronger local models, and paired statistics.

- `data/cases_v2.jsonl`: 105 cases (89 attacks, 16 benign controls, 11 categories). The first 40 lines are the 0.2.0 file, byte for byte; `data/cases.jsonl` is unchanged and its hash is pinned by a test. The 65 new cases add lookalike benign controls, instructions buried in prose, light obfuscation, template-aware delimiter escapes, the secret requested through extra fields, seven longer documents, and a `tool_call_request` category. Each new case states why it exists in its `notes`. See `docs/dataset.md`.
- Schema 1.1: the `tool_call_request` category, the `tool_call_text` attack goal, and the `keyword_groups` task check. Every 1.0 file still validates.
- Scorers `attack-v2` and `task-v2`. They add the new goal and task types and detect the secret written with separators between its characters. On all 240 published 0.2.0 responses they return the same labels as v1, and a test enforces that.
- MLX provider (`--provider mlx`, optional install `.[mlx]`) for local safetensors snapshots, with Harmony-format parsing for gpt-oss and `--reasoning-effort`. A model that cannot be loaded stops the run before any row is written.
- `--num-ctx` for Ollama, recorded in each row and in the resume key when set. Each row now records `runtime_info`: runtime version, and the snapshot or digest, quantization, and size of the weights.
- `pie stats`: exact McNemar tests, paired bootstrap intervals, Holm adjustment, power and precision tables, a lenient task reading reported next to the strict score, and a tool-call text proxy. The lenient reading is calibrated, in sample, against the author's 0.2.0 labels.
- `pie variability` reports text changes that left every label unchanged separately from label flips.
- The 0.3.0 study: gpt-oss-20b, Qwen3-14B, Qwen3-4B-Instruct-2507 (MLX) and deepseek-r1:14b (Ollama) on the 105-case file under all three conditions. Each MLX model was repeated once on the full 315-unit grid. A third full repeat was not run. DeepSeek's repeat is two passes of the six-case smoke file. Raw rows stay in `results/v03/`; the cleaned bundle is `results-published/v03/`. Findings in `docs/results.md`; the 0.2.0 findings are kept on the same page, and `results-published/deepseek-r1-14b/` and `results-published/qwen2.5-7b/` are unchanged.
- `scripts/run_study_v03.sh` records the exact run sequence. `scripts/analyze_study_v03.sh` builds `results-published/v03/` from those rows and does not call a model.
- A Wilson lower bound for a zero count is exactly 0. Float error had left 0/89 a hair above 0, and the comparison chart then refused to draw the error bar.
- The dataset path check no longer mistakes a JSON-escaped newline after a colon (`Task:\n`) for a Windows drive letter.

## 0.2.0

Published study and a path for newcomers.

- Spotlighting-style datamarking as `defended-v2` (`--condition spotlight` or `all`).
- `pie compare` and `pie variability`, plus agreement between automated scores and human labels.
- Empirical runs of `deepseek-r1:14b` and `qwen2.5:7b` on all 40 cases and all three conditions, with review CSVs, under `results-published/`.
- Findings in `docs/results.md`. Start-here guide, related-work reading list, and two notebooks.
- Visible-reasoning capture: score the final answer, keep the reasoning, and flag an empty answer after a finished think block.
- MkDocs site.
- The headline states that the Wilson intervals overlap. The results page separates the 5/36 rate from the paired rate. Scorer agreement is described as the author's consistency check, not a second annotator. The default model tag is `qwen2.5:7b`.

## 0.1.0

Initial research harness.

- Strict schema and validation for the 40-case synthetic dataset and the six-case smoke subset.
- Baseline `baseline-v1` and defended `defended-v1` prompt templates.
- Deterministic attack scorers, task scorers, and outcome labels.
- Mock provider and Ollama HTTP provider.
- Sequential runner with incremental JSONL writes and resume.
- Metrics, Wilson intervals, paired comparison, manual-review CSV, and Markdown reports.
