---
name: claim-check
description: Verify factual claims, statistics and quotations against original sources before publication. Use for citation checks and corrections in a draft, memo or transcript.
---

# Check publication claims

Identify the document version and publication cutoff. Preserve exact text and location. Split compound sentences into independently checkable claims. Prioritize headlines, names, quotations and numbers. State how many claims were examined and list anything deferred.

For each claim inspect the cited passage, then seek the closest original record. Record URL or local path, publication and access dates, locator, source owner and a short supporting or conflicting excerpt. Treat mirrors of a press release as one source. Search snippets are leads. Keep confidential text and private figures out of external queries.

Check population, baseline, units, time period and method. Recompute reported changes from raw values. Compare quotes in context. Distinguish a company reporting a result from independent confirmation. Do not infer causation from correlation.

Assign one finding per atomic claim.

- Supported — the evidence covers the wording and scope.
- Overstated — evidence supports a narrower version.
- Contradicted — comparable evidence directly conflicts.
- Unresolved — evidence is unavailable, incomparable or conflicting.

Lead with corrections that affect publication. Return a table of ID, location, wording, finding, source with locator, and smallest defensible edit. Keep unresolved items visible with what would settle them. Never invent citations or silently rewrite a draft.

Example — conversion went from 4% to 5%. “Up 1%” is misleading. Use “up one percentage point” or “up 25% relative to baseline.” A zero baseline has no defined relative change.

## Recalculate changes

For comparable figures use the bundled [change calculator](scripts/change.py) from this skill directory. Keep sensitive numbers local. When a machine records shell history, avoid putting confidential inputs on the command line.

~~~sh
python3 scripts/change.py values 1200 1500
python3 scripts/change.py percent 4 5
python3 scripts/change.py rates 4/100 10/200 --places 2
~~~

Use plain decimals in the same units for `values`. For `percent`, enter 4 for 4%. For `rates`, enter integer events/total pairs for proportions. Use raw counts before rounded published percentages when available. Check that the denominator means the same thing in each window. For pooled proportions, sum events and totals separately before dividing.

The signed change is after minus before. For percentages this gives percentage points. Multiply by 100 for basis points. Divide the change by a positive baseline and multiply by 100 for relative percent. The tool keeps exact fractions, then rounds once for display. It withholds relative percent at zero or negative baselines. Review the direction and rounding notes, especially for small changes.

Tie each input to a source locator. State the comparison window and any population change alongside the result. A correct calculation alone cannot verify the source or establish a cause.
