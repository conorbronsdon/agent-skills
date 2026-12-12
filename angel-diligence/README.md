# Angel Diligence

![angel-diligence demo](docs/demo.gif)

Pre-investment research and deal-memo generation for angel investors. Give it a company name (plus optional deck notes, founders, round details) and it runs parallel web research under strict citation rules, then writes a nine-section memo: Snapshot, Team, Market, Product & moat, Traction, Competition, Risks, Open questions for the founder call, and a Verdict scaffold. It never outputs an invest/pass call. The human decides.

Two rules do most of the work: every factual claim needs a fetched URL or gets marked "could not verify", and everything sourced only from the company itself is labeled "claimed" rather than "verified". Deck contents never go into web searches.

See [SKILL.md](SKILL.md) for full instructions and [patterns/research-prompts.md](patterns/research-prompts.md) for the subagent templates.

A full, clearly-labeled **illustrative** memo — GitLab reconstructed at its
Series A moment (September 2015) from public sources, with the outcome now known —
is in [examples/illustrative-memo.md](examples/illustrative-memo.md). It shows all
nine sections end to end. (It is a teaching artifact, not real diligence on
GitLab; the skill is meant to be run live against a current private company.)

## Fictional example output (abbreviated)

```markdown
## 5. Traction
- [verified] Acme engineering reports production use. Payment unknown
  (acme.dev/blog/llm-evals, 2026-03-12)
- [claimed] "200+ teams" on homepage; could not verify independently (vectorgate.io, 2026-05)
- [verified] 4.1k GitHub stars, 38 contributors, last release 2026-05-28. Caveat:
  stars are gameable and weakly correlated with revenue (github.com/vectorgate/core)
- [claimed] 6 roles advertised, 4 engineering (vectorgate.io/careers, accessed 2026-06-11)

## 7. Risks (top 5)
1. Incumbent feature risk: LangChain shipped overlapping evals tooling 2026-04.
   Changes my mind: win rate vs incumbents in the next 2 quarters, from references.
2. Usage concentration is unknown. Changes my mind: a second verified
   production customer outside the partner's network.
...

## 9. Verdict scaffold
- Strongest signal for: Acme reports production use.
- Strongest signal against: no moat found beyond execution speed; incumbents are
  one release away.
- Valuation-moving unknowns: real revenue vs design-partner credits, and
  whether the data flywheel claim survives the founder call.
- Decision is yours. This memo is evidence, not advice.
```

## Public evidence check

For repeat research, keep a local JSON array of public claims alongside each
memo. Start with the [fictional example](examples/public-ledger.json). From
the skill directory with Python 3.9 or later, run

```sh
python3 scripts/ledger.py examples/public-ledger.json --as-of 2026-12-01
```

C1 has two links but one origin, and both the claim and sources are over six
calendar months old. C2 documents pilot use only. C3 stays unresolved.

- Give each question a stable ID like `C1`. Record the exact `value` as text,
  `definition` including units and period, `as_of` date and a `disproof` test.
- In `sources`, record each public URL once with its owner, published date
  (or `undated`), and date fetched. Use YYYY-MM-DD for dates.
- Assign a shared `group` to every copy of an announcement. Set `basis` to
  `company` for that whole group, `independent` for first-hand outside
  confirmation, or `unresolved` for inconclusive evidence.
- Use `claimed` for company evidence, `verified` only after reviewing independent
  support, and `unknown` when unresolved. An empty source list is allowed only
  for unknowns. Keep private terms and deck notes outside these public ledgers.

Add `--previous PRIOR.json` for a comparison by ID. A new fetch date or source
order alone leaves a claim unchanged. Check missing IDs and changes in units
or time windows before drawing conclusions. The checker reports only IDs,
counts, flags and changed field names. It never fetches pages or decides
whether a passage actually supports the claim.
