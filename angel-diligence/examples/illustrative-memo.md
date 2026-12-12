# ILLUSTRATIVE DEAL MEMO — GitLab, Series A era (September 2015), reconstructed from public sources

> **READ THIS FIRST — THIS IS AN ILLUSTRATIVE EXAMPLE, NOT REAL DILIGENCE.**
> It demonstrates the *output shape* of the angel-diligence skill on a company
> whose early history is now public record and whose outcome is known (GitLab
> IPO'd on NASDAQ in October 2021). It was written in 2026 by reconstructing the
> September-2015 moment from public reporting; the skill is meant to be run live
> against a *current* private company, where you would fetch each page fresh.
> Because this is a reconstruction, the recency and confidentiality machinery is
> simulated: the "as-of date" is pinned to **2015-09-17** (the Series A
> announcement) and every fact is dated to its source. Two-to-four entries per
> section, not exhaustive — see the SKILL.md for the full nine-section spec.
> No deck was used; everything here is public. Do not cite this as investment
> research on GitLab.
>
> **As-of date (anchors every recency call): 2015-09-17.**
> **Deal structure (illustrative):** direct primary into the Series A. (If this
> were an SPV, the Snapshot would note fees, carry, and usually no information
> rights; if a secondary, that the quoted round price is not your price.)

## 1. Snapshot

GitLab sells a self-hostable code-collaboration platform (Git repository
management + code review) on an open-core model: a free community edition and SaaS
tier, plus a paid Enterprise Edition for larger orgs.

- **Stage / round:** Series A, $4M led by Khosla Ventures *(reported by TechCrunch,
  2015-09-17)*. Followed a $1.5M seed in July 2015 *(retrospective source — Wikipedia /
  GitLab seed announcement, 2015)*.
- **Ask (illustrative):** participation in the $4M Series A — *provided by user
  in this example; not a real allocation.*
- **Built from public sources only.** No private materials used.

## 2. Team

- **Sytse "Sid" Sijbrandij — CEO/co-founder.** Discovered the open-source project
  in the Netherlands ~2012 and incorporated GitLab Inc. (2014) to commercialize it
  *(retrospective source — Wikipedia, 2026 access)*. Ran the company through Y Combinator
  Winter 2015 *(YC company profile, accessed 2026)*.
- **Dmitriy Zaporozhets — co-founder, original author.** Created the GitLab
  open-source project in Ukraine in 2011; substantial, long-running public
  technical footprint as the project's originator *(retrospective source — Wikipedia, 2026
  access)*. For a "technical founder" claim, this is the rare case where the
  public commit history *is* the résumé.
- **Red flags:** no red flags found in public sources. (Note the structural
  fact, not a flag: fully distributed/remote from inception — a hiring and
  management bet that in 2015 was unusual and unproven at scale.)

## 3. Market

- **Who pays:** engineering orgs that need self-hosted/on-prem source control and
  review — in 2015, disproportionately security- or compliance-constrained
  enterprises that could not put code in a third-party cloud. The buyer is the
  VP-Eng / platform team, not the individual developer who adopts the free tier.
- **Bottom-up sizing withheld.** TechCrunch (2015-09-17) reports a claim
  of 100,000+ organizations using the self-hosted product. Paying organizations
  could be a small subset. Annual opportunity from this base would be eligible
  organizations × paid conversion rate × annual contract value. These sources
  do not establish any of those three inputs.
- **Timing thesis:** Git had won as the version-control standard, and a wave of
  enterprises wanted GitHub-style workflows *without* sending code to a vendor
  cloud — buildable/sellable in 2015 in a way it wasn't a few years earlier.

## 4. Product & moat

- **Real today (2015):** shipping product with a paid Enterprise Edition already
  generating revenue; v8.0 announced for 2015-09-22 with concrete perf claims
  *(reported by TechCrunch, 2015-09-17)*. This is a real product surface, not a
  landing page.
- **Candidate moats:** (a) **open-source distribution flywheel** — the free,
  self-hosted edition is the top-of-funnel and the on-prem install base is large;
  claimed distribution (100k+ orgs). (b) **Workflow lock-in** once a team's review and
  CI lives in GitLab. Evidence here is thin in public sources as of 2015.
- **Honest assessment:** the durable advantage is distribution + open-source
  community, not a technical moat — a well-funded competitor (notably GitHub) can
  match features. The bet is that the open-core + self-host wedge compounds faster
  than incumbents can serve the on-prem buyer.

## 5. Traction

- **[claimed]** 100,000+ organizations running GitLab on-premises *(TechCrunch,
  2015-09-17)*.
- **[claimed]** Named enterprise users include NASA, CERN, SpaceX, IBM, Alibaba,
  Expedia, O'Reilly *(TechCrunch, 2015-09-17 — customer confirmations
  missing from this source set)*.
- **[claimed]** Reported cash-flow positive shortly before the round *(TechCrunch,
  2015-09-17)* — unusual at Series A and a real signal, though the underlying
  revenue figure was not disclosed (so the *magnitude* is could-not-verify).
- **[claimed → could not verify]** Specific paid-customer count beyond "hundreds
  of companies, mostly large orgs": no precise number in public sources.

## 6. Competition

- **Direct:** GitHub (the dominant hosted incumbent; the obvious "why doesn't the
  platform just add this" risk — except GitHub's model is cloud-hosted, so the
  on-prem/self-host wedge is exactly GitLab's differentiation). Atlassian
  Bitbucket/Stash in the enterprise self-host lane.
- **Incumbent question:** if GitHub ships a credible self-managed enterprise
  offering, GitLab's wedge narrows. Survival story: own the open-source/self-host
  community and out-iterate on the integrated DevOps surface (CI/CD etc.) before
  the incumbent does.

## 7. Risks (top 5, abbreviated to 3 for the example)

1. **Monetization-of-open-source risk.** Huge free install base, undisclosed paid
   conversion. *Changes my mind:* a disclosed paid-customer count and
   net-revenue-retention figure.
2. **Incumbent (GitHub) moves on-prem.** *Changes my mind:* GitLab sustains
   feature/velocity lead on the integrated DevOps surface, verified by enterprise
   references.
3. **All-remote at scale is unproven (in 2015).** *Changes my mind:* evidence the
   distributed model keeps hiring/retention healthy past ~100 people.

## 8. Open questions for the founder call

1. Paid Enterprise customer count and revenue run-rate, and free-to-paid
   conversion rate among the reported 100k+ on-prem orgs?
2. Net revenue retention / expansion within existing Enterprise accounts?
3. Of the named logos (NASA, CERN, SpaceX, …), which are paying Enterprise vs.
   free self-host?
4. What is the CI/CD and broader-DevOps roadmap, and the timeline to land it
   before GitHub does?
5. How does the all-remote model hold up through the next 2-3x headcount?

## 9. Verdict scaffold

*Not a recommendation.*

- **Strongest signal for:** a reported 100k+ organizations using the self-hosted
  product suggests a potential audience for Enterprise. The installation count
  and conversion to paid plans need independent checks.
- **Strongest signal against:** no durable technical moat; the advantage is
  distribution and community, which a well-resourced incumbent can contest, and the
  paid-conversion economics are not visible in public sources.
- **Valuation-moving unknowns:** (1) actual paid revenue and free-to-paid
  conversion rate; (2) net revenue retention in Enterprise accounts. These two move
  the price more than anything else and are exactly what the founder call should
  pin down.
- **Decision is yours. This memo is evidence, not advice.**

## Sources

- https://techcrunch.com/2015/09/17/gitlab-raises-4m-series-a-round-from-khosla-ventures-for-its-open-source-collaboration-platform/ — Series A amount/lead/date, 100k+ on-prem orgs, named customers, cash-flow-positive, open-core tiers, v8.0. (accessed 2026-06-11)
- https://en.wikipedia.org/wiki/GitLab_Inc. — founding (2011), founders, YC W2015, $1.5M seed, $4M Series A, all-remote structure, and the known outcome (NASDAQ IPO 2021-10-14). (accessed 2026-06-11)
- https://www.ycombinator.com/companies/gitlab — YC Winter 2015 confirmation. (accessed 2026-06-11)
