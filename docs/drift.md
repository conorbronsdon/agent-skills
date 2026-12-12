# Reviewing skill drift

The [skill checks workflow](../.github/workflows/skill-checks.yml) runs on pull requests, pushes to main, Mondays at 07:21 UTC and manual dispatch. It reads the public upstream main branches without publishing or changing any files. The CLI and validator used as tools are pinned to reviewed commits.

## Ownership

| Collection | Owner | What to keep aligned |
| --- | --- | --- |
| recover, reconcile | agent-workspace | Worktree and reconciliation behavior with fixed paths here, plus the exact overlap helper |
| session-management | agent-workspace | The four separate start, end, today and update workflows, combined here |
| skill-creator | agent-skill-builder | Creation guidance only, with the frontmatter reference copied verbatim |
| eval-integrity | eval-integrity | Audit dimensions and evidence rules in the compact Markdown report |

The [manifest](../.ssot.yaml) pins both sides of each adapted pair. These pins identify a reviewed difference. They do not prove semantic equivalence. The reference and comparison helper each use exact comparison and a local pin. Source comments point to the reviewed upstream revision.

## Reproduce locally

Use sibling checkouts named agent-skills, agent-workspace, agent-skill-builder, eval-integrity and context-drift. Use context-drift commit 6d78a6d or later. From agent-skills run

```sh
python3 ../context-drift/ssot_check.py vendor -f .ssot.yaml --diff
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s field-skills/tests -v
python3 ../agent-skill-builder/scripts/validate_skill.py --profile agentskills field-skills/skills/*
python3 ../context-drift/ssot_check.py budget --root .
```

Local comparisons read working trees. Confirm the intended branches and local changes first. The regression suite checks installations, audit and scoring tools, case coverage and saved synthetic replies. It makes no live model calls.

## Resolve a failure

1. For an unavailable file or checkout, restore access or verify a move before changing any pin.
2. For an upstream change, compare the old source comment with the new upstream commit. For example, use `git -C ../agent-workspace diff OLD_SHA HEAD -- skills/start/SKILL.md`. Review local changes separately. The vendor diff shows the current pair including intentional differences.
3. Port relevant changes, keep deliberate differences documented, and update the source comment with the reviewed upstream revision. For the exact reference, copy the upstream text including its snapshot date.
4. Run `python3 ../context-drift/ssot_check.py vendor -f .ssot.yaml --print-sha`. Update only reviewed hashes. A bundled session edit changes the local hash in all four rows. Keep the reference and helper free of an upstream hash so equality stays mandatory.
5. Rerun checks and submit the source, rationale and pin changes together. Never refresh hashes automatically after a failed comparison.
