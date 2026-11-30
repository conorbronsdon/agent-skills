# Code Review

Risk-tiered PR review orchestrator. It sets a tier from what the PR changes, sends one packet for the exact head commit to an independent reviewer from a different model family, and runs parallel subagent lenses (adversarial, operational, reference-comparison) and GitHub Copilot alongside it. Findings are verified against the files before anything is fixed, then sorted into fix-now / stale re-flag / file-as-issue buckets. Each completed review leaves a receipt naming the commit it saw, so a review of an older commit is visible as stale. Copilot is capped at two rounds because round three is mostly stale re-flags. Run with `/code-review [pr-number-or-branch]`.

Built from a real deployment: across five review rounds on a Vercel-hosted Next.js PR, Copilot caught the line-level issues while the subagents caught the P0 architectural miss (`maxDuration`) Copilot missed in every round, plus a persistent-replay vector and four operational issues. The tiers, the independent-reviewer rule and the receipts came later, from running this on agent-written PRs every day: a model reviewing its own family's code misses what that family misses, and a review of an older commit says nothing about the current one.

See [SKILL.md](SKILL.md) for the full workflow and [patterns/subagent-prompts.md](patterns/subagent-prompts.md) for the paste-ready subagent briefs.
