# Field skills

Eight standalone Markdown workflows for agent runtimes that discover SKILL.md directories. Each skill includes its own instructions. The installer and optional tools require Python 3.9+ and only the standard library.

## Install

From this extracted directory, preview your destination and copy the skills you want.

```sh
python3 install.py /path/to/project/.agents/skills --dry-run
python3 install.py /path/to/project/.agents/skills
```

For Claude Code, use the project's .claude/skills directory. To select a subset append names, for example `python3 install.py /path/to/project/.claude/skills interview-prep claim-check`. Existing destinations stop installation before copying. Keep local modifications when upgrading. Restart or refresh discovery as required by your runtime.

## Try a workflow

| Skill | Example request |
|---|---|
| interview-prep | Use these two interviews and the launch post to plan 30 minutes with the CTO. Identify one question to cut. |
| content-repurpose | Adapt this transcript for LinkedIn and a newsletter. Give the editor exact source anchors. |
| claim-check | Check our claim of 25% growth against the attached monthly report. |
| decision-review | Review our April pricing decision against the original targets and the June cohort. |
| repo-health | Check whether the README quickstart still works on this release. |
| context-health | Why does the agent miss instructions in our nested project? Trace the context it receives. |
| skill-audit | Compare the two skill roots and identify conflicting installations. |
| skill-eval | Evaluate these saved responses against our frozen trigger tests. |

## Worked example — a setup-flow interview

Use the invented [interview](examples/interview.txt) and [excerpts](examples/excerpts.json)
to verify a clip and its numbers. Run from this directory.

```sh
python3 skills/content-repurpose/scripts/locate.py examples/interview.txt examples/excerpts.json
python3 skills/claim-check/scripts/change.py rates 4/100 10/200
```

The excerpts start on lines 2, 4 and 6. The completion rate went from 4% to
5%, up one percentage point or 25% relative to the original rate. Returning
users also joined the trial. Keep that qualification in a clip or headline.
The transcript supplies no timestamps, so timing is pending.

## Check installations and behavior

Run the tools directly from this directory.

```sh
python3 skills/skill-audit/scripts/audit.py skills
python3 skills/skill-eval/scripts/score.py examples/cases.json examples/observations.json
python3 -m unittest discover tests
```

Use `--prompts-only` with the cases file alone to prepare prompts and opaque IDs. For a routing test, capture the actual skill name in each positive observation. Compare results using `--baseline earlier-observations.json` alongside the cases and current observations. The report lists regressions, improvements and cases still failing.

For repeatability, use `--repeat another-run.json` for each additional trial of the same revision. To include human judgments, export `--review-sheet` with the same inputs, have a reviewer fill in decisions and reasons, then rerun with `--reviews review.json`. See [grading and review](skills/skill-eval/SKILL.md#human-review). The sheet contains exact replies. Store it privately.

The examples use synthetic observations to illustrate the scoring format. To evaluate an agent, run prompts in clean sessions and replace the observations with actual replies and routing traces. Do not give the agent the expected terms. A matching substring can occur inside a denial. Review the human criterion for every case.

To verify a full installation, save a clean inventory outside both skill trees and compare by name. Exit 1 flags inventory findings or changes. Invalid baselines return 2. Reports contain local paths, so keep them private.

```sh
python3 skills/skill-audit/scripts/audit.py skills > expected-skills.json
python3 skills/skill-audit/scripts/audit.py /path/to/project/.agents/skills --baseline expected-skills.json
```

The audit reads regular files under the supplied skill roots and skips symlinks when hashing. It identifies possible conflicts. Verify active runtime scope and inspect upstream changes before replacing a copy. Context and repository checks can use an existing trusted context-drift installation. No external service is required to install or run these tools.
