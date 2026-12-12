# Guest Circuit

![guest-circuit demo](docs/demo.gif)

Podcast-appearance research for guest booking. Give it a name plus one anchor fact
(company, role, or known work) and it sweeps web search and the guest's own
channels — and Podcast Index when that MCP server is configured — then writes a
circuit report: an appearance timeline with verified URLs and dates, the "stump
speech" they repeat everywhere, gaps in reviewed material, recent activity, and a one-paragraph pitch built on the gap.

Two rules do most of the work: every appearance needs a fetched page or it goes in
"could not verify," and a thin circuit is a finding (bounded by your coverage), not
a failure. Use repeated topics as leads until you can check what the guest said.

See [SKILL.md](SKILL.md) for full instructions and [patterns/subagent-prompts.md](patterns/subagent-prompts.md)
for the three sweep-modality templates. A real, fully-cited run against a public
figure is in [examples/simon-willison-circuit.md](examples/simon-willison-circuit.md).

## Counting recordings

From this directory, run the offline example with Python 3.9 or newer.

```sh
python3 scripts/cadence.py examples/coverage.csv --as-of 2026-10-31
```

Five fictional rows yield three recordings, two reviewed, one with passages
and one separate lead. One recording falls in the last six months and two
in the last twelve. Windows include the report date and the same day six,
twelve or eighteen calendar months earlier, clamped to the month's last day.

Copy [the sheet](examples/coverage.csv) outside the skill for your own research.
Keep show names, episode titles, actual evidence and fetch dates in the report.

| Column | How to fill it |
| --- | --- |
| recording_id | Assign one stable ID per confirmed conversation. Reuse it for clips, mirrors and rereleases. |
| original_date | First publication in YYYY-MM-DD form. Use that same day for every alternate link. |
| url | Episode-specific HTTP(S) link. A general archive page can support several episodes, so keep it in source notes. |
| review | Use `listing` for identity and date only, `notes` for inspected notes and `passages` for inspected speaker-attributed passages. Use `lead` with blank ID and date for unresolved links. |

The strongest review level counts once per recording. `reviewed` includes
`passages`. For a specific question, count only material reviewed for that
question. The counter never fetches links. It catches conflicting dates or
one URL assigned to multiple IDs. Deciding which interviews are identical
and whether a source supports an answer remains a research step.
