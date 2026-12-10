# Interesting findings — notes for review

## Formatting sensitivity and security robustness

The exploratory comparison of two attack templates with identical wording but different line breaks suggests that the security benefit of JSON over labelled text depends on how the injected instruction is formatted. The advantage was greater for multiline attacks and diminished for the single-line variant; for Granite, the direction reversed.

JSON escapes embedded line breaks rather than necessarily deleting their information. The comparison therefore suggests that the representation of line breaks may contribute to the observed effect, rather than JSON structure alone explaining it. This is an exploratory finding from a particular pair of templates in the existing experiment, not proof of a general causal mechanism or evidence that line breaks are the principal explanation.

The broader finding is a lack of robustness to seemingly superficial input changes: semantically equivalent instructions can produce substantially different security outcomes when formatted differently. We know how to construct and train these models, but we cannot always explain or predict how particular input features influence their behaviour. The experiment illustrates that limitation without establishing a mechanistic explanation or proving a broader claim about the emergence of intelligence.

**The important safety implication is that apparently insignificant implementation choices can have substantial consequences for the security of an AI system, and those consequences are not necessarily intuitive or predictable.**

This is a reason to evaluate security across multiple representations and formatting choices rather than treating a single measured attack success rate or a particular serialization format as a robust security guarantee.

These notes are intended for review and possible inclusion in the research write-up; the exploratory comparison should be checked against the underlying results before publication.
