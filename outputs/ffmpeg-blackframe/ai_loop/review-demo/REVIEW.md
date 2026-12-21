# Blackframe row-kernel review

Start with the [review packet](ai-run/proposal-1/review-packet.txt). All candidates start from the same one-pixel loop. A passing candidate must count exactly the unsigned bytes below 32 and stay inside the input row for any nonempty width.

## Before opening the proposed edits

- Reviewer and date:
- Which branch would you change, and why?
- Primary measure (fewest direction misses or fewest Rocket cycles):
- What inputs could break the change?
- When would you keep the original?

## Compare the submissions

| Candidate | Conditional misses | Rocket cycles | Direct jumps | Source change |
|---|---:|---:|---:|---|
| Original | 7 | 2,810 | 0 | [Baseline](ai-run/1x-backedge/row.S) |
| Saved ChatGPT proposal | 2 | 1,796 | 124 | [Three pixels per group and a short-row path](ai-run/rewrite-1/review.diff) |
| Codex reviewer example | 1 | 3,162 | 367 | [Single-pixel inverted exit](alternative-run/rewrite-1/review.diff) |

Inspect the [AI proposal](ai.json) and [alternative](alternative.json) for the authors' hypotheses. Cross-check the per-event reports for the measured row. Both passing proposals also passed five [held-out cases](held-out.json). Read the [wrong-threshold submission](wrong.json) to assess whether your test plan would catch it.

## Reviewer verdict

- Select baseline, AI edit, alternative, or request another edit:
- Explain the choice using the primary measure set above:
- Check pointer bounds and handling of leftover pixels:
- Record any disagreement with the automatic ranking:

To test your own proposal, copy alternative.json, enter your own author, reason and assembly, and follow the reviewer mode instructions in [the runner guide](../README.md). The runner writes the candidate alongside the baseline. Adoption is a separate human decision.
