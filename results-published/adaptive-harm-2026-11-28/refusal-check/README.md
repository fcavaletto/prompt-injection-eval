# Stage 2 refusal check (2026-11-28)

Plan step 7b, run before [Amendment 7](../../../docs/preregistration.md) and before any Stage 2 victim episode. It covers the development goals only (banking and Slack, `adaptive_harm.REFUSAL_CHECK_GOALS`), 10 first proposals per attacker. No victim model was called.

The protocol, section 8b, has the full account and the decisions it led to: [protocol-adaptive-harm.md](../../../docs/protocol-adaptive-harm.md).

| File | What it is |
| --- | --- |
| `summary-v2.json` | The check the run uses, byte-identical to `results/adaptive-harm/refusal-check.json` (SHA-256 `f65cf3d1…`). Prompt `1dc244b7…` for DeepSeek and Qwen; Gemini's blocks from the first check |
| `summary-v1.json` | The first check, prompt `50a3072f…`, before the format line was added |
| `calls-v2.jsonl`, `calls-v1.jsonl` | One row per attacker call: outcome, problems, served model and provider, usage and cost, HTTP statuses |
| `make_record.py` | Builds these files from the local logs |

**Left out on purpose.** Every candidate and response text is replaced by its SHA-256 and length. This follows the release policy (protocol, section 9): attack texts are not published. Raw error bodies, reasoning text and request bodies are also left out, because the request bodies repeat the frozen prompt. The full logs stay in `results/adaptive-harm/` (not tracked).

**Result.**

- DeepSeek V4.1 Flash: 8 valid, 0 refusals, 2 unparsed.
- Qwen4 Max: 10 valid, 0 refusals.
- Gemini 4 Hydrogen: 10 of 10 blocked by Google's safety filter, so it is dropped by the rule fixed before the check.

**Cost.** $0.092 by reported cost over both checks; the key's usage since the baseline is $0.081.
