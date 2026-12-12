---
name: repo-health
description: Review one repository or a named portfolio for release consistency, installability, broken documentation, demo freshness and maintenance priorities. Use for a release or maintenance review.
---

# Check what a new user would encounter

Limit discovery to the specified roots. Record repository, branch, full commit, local changes and review date. Read maintenance policy, contributor instructions and CI definitions before ranking work. Avoid generating feature requests for archived or maintenance-only projects.

1. Follow the advertised install route on paper. Resolve referenced paths, package names, supported versions, working directory and prerequisites. Compare a clean installation's expected files with actual packaging rules. For trusted code and authorized execution, test in an isolated temporary project, including a path with spaces. Never publish or change global settings.
2. Compare CLI, package, plugin, release tag and changelog versions. Distinguish unreleased work and documented compatibility pins. Use a trusted context-drift check when a manifest is present.
3. Resolve local README links and embeds relative to their source file. Compare recorded demo commands with current help and examples. A newer commit is only a reason to inspect the demo. Report a stale demo only with a concrete mismatch.
4. Check actual CI results against the reviewed commit. Missing access means unknown. Where available, run documented tests on trusted local code and record command, status and omissions.

Return a portfolio table with revision, installation, docs, release and tests marked pass, fail, unknown or inapplicable. For each failure give file and line, reproduction, user impact, smallest repair and verification. Rank a broken first install above cosmetic drift. Keep the report local unless asked to publish.
