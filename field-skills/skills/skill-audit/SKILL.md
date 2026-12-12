---
name: skill-audit
description: Inventory installed SKILL.md packages, detect duplicate names and divergent copies, inspect local references, and check runtime compatibility. Use when skills conflict or behave differently across installations.
---

# Audit installed skills

Choose the actual runtime and explicitly scoped skill roots. Run the bundled Python 3 script [audit.py](scripts/audit.py) with one or more directories. Pass a parent of skill packages or a package itself. The script reads local files and returns JSON. Exit 0 means no flagged inventory issues, 1 means findings, 2 means invalid invocation.

For a repeatable comparison, save a clean inventory outside the scanned tree. Use the same selection of packages for both scans.

~~~sh
python3 scripts/audit.py /path/to/expected/skills > ../expected-skills.json
python3 scripts/audit.py /path/to/installed/skills --baseline ../expected-skills.json
~~~

The report groups skill names as added, missing, changed, unchanged or ambiguous across roots. A difference returns 1. Check scan issues first. A missing package in an incomplete scan can reflect an unreadable path or a skipped symlink. Pass an intended linked directory explicitly to include it. Never treat an incomplete scan as evidence of removal.

Compare package fingerprints and names. Two different packages sharing a name can shadow each other. An identical copy may be intentional. Establish which installation is active from runtime scope before suggesting removal. Hash differences alone cannot identify the authoritative copy. Inspect local customization and declared upstream revisions.

The scanner recognizes simple scalar name fields and inline relative Markdown links. It skips fenced examples and single-line code spans. Review reference-style links and multiline markup manually. For full frontmatter checks use the trusted agent-skill-builder validator with the intended profile. Run context-drift budget for runtime limits if available. Distinguish unsupported fields from observed runtime failures.

Read descriptions in overlapping groups. Test a positive request and a neighboring request for each, recording whether routing was observed or inferred. Report active path, competing path, evidence, user impact and a specific fix. Include unavailable checks. Never delete or overwrite an installation during audit.
