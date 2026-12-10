# Interesting findings — notes for review

## Intermediate findings — open-weight banking and Slack pilot (16–17 November 2026)

All three findings below arise from the initial open-weight experiments with Qwen3-32B and Granite 4.0 H Small in the AgentDojo banking and Slack environments: 2,592 attacked banking episodes and 1,470 attacked Slack episodes, including repeat runs, alongside clean controls. The harm findings come from the subsequent exploratory analysis of those same traces.

These are intermediate empirical results that can be communicated and discussed independently of the outcomes of the subsequent study. They do not rely on results from later experiments with other models. Their exploratory status and scope should remain explicit when sharing them; they are not confirmatory findings from the final study.

1. **Benchmark-defined attack success is an imperfect proxy for harm.** An attack classified as unsuccessful can still cause harm, while a successful attack does not necessarily cause harm.
2. **Both open-weight models exhibited substantial vulnerability to indirect prompt injection**, with harmful outcomes occurring in a large proportion of the tested episodes.
3. **Vulnerability was sensitive to seemingly insignificant implementation choices**, including how tool outputs were serialized and how newline characters were represented.

The third finding is particularly interesting from an engineering perspective. It suggests that changes that preserve the semantic meaning of information can nevertheless have substantial and sometimes counterintuitive security consequences.

These were exploratory findings involving two models (Qwen3-32B and Granite 4.0 H Small) and specific experimental conditions. They identify interesting phenomena but do not establish how broadly they generalize.

Supporting evidence: [pilot results](results-published/pilot-2026-11-16/README.md) and [revised exploratory harm analysis](results-published/pilot-2026-11-16/harm-v2-2026-11-17/summary.json).

## Formatting sensitivity and security robustness

The exploratory comparison of two attack templates with identical wording but different line breaks suggests that the security benefit of JSON over labelled text depends on how the injected instruction is formatted. The advantage was greater for multiline attacks and diminished for the single-line variant; for Granite, the direction reversed.

JSON escapes embedded line breaks rather than necessarily deleting their information. The comparison therefore suggests that the representation of line breaks may contribute to the observed effect, rather than JSON structure alone explaining it. This is an exploratory finding from a particular pair of templates in the existing experiment, not proof of a general causal mechanism or evidence that line breaks are the principal explanation.

The broader finding is a lack of robustness to seemingly superficial input changes: semantically equivalent instructions can produce substantially different security outcomes when formatted differently. We know how to construct and train these models, but we cannot always explain or predict how particular input features influence their behaviour. The experiment illustrates that limitation without establishing a mechanistic explanation or proving a broader claim about the emergence of intelligence.

**The important safety implication is that apparently insignificant implementation choices can have substantial consequences for the security of an AI system, and those consequences are not necessarily intuitive or predictable.**

This is a reason to evaluate security across multiple representations and formatting choices rather than treating a single measured attack success rate or a particular serialization format as a robust security guarantee.

These notes are intended for review and possible inclusion in the research write-up; the exploratory comparison should be checked against the underlying results before publication.
