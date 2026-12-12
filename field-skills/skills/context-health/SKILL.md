---
name: context-health
description: Diagnose missing agent instructions, truncated project memory, stale copied skills or conflicting facts across a specified workspace. Use when a runtime appears to ignore context.
---

# Trace the context a session receives

Identify the runtime, starting directory, project root and any explicit budget overrides. Restrict checks to the requested roots. Never assume personal memory or global settings were inspected.

Trace instruction order from root to working directory. For Codex prefer a nonempty AGENTS.override.md over AGENTS.md per directory. For Claude distinguish startup files, scoped rules and on-demand files. Record file paths and line ranges without copying private memory into the report.

Use a trusted local context-drift CLI where available. Run `budget --root PROJECT --preset all` when checking the built-in defaults alongside declared budgets. Without explicit presets a manifest's budgets replace the defaults. Label custom runtime overrides and avoid double-counting the same file. For a configured manifest, `check` also runs declared vendor and budget comparisons. Use `vendor --diff` only for a focused review. A difference between unpinned files cannot identify which one changed. Record version, command, exit status and skipped checks. Do not fetch remote copies without authorization. Use skill-audit for conflicting installations.

Without the CLI, count UTF-8 bytes and lines separately. Under the default Claude memory preset check the first 200 lines or 25,000 bytes, whichever binds first. For the default Codex project chain check 32,768 bytes including separators. Label these estimates and distinguish an advisory size from proven truncation. Report the first affected location and whether the boundary splits a section.

Return an ordered load map, then affected instruction, evidence, consequence and minimal correction. Separate unreadable, unavailable and passing checks. Recommend moving an index entry above the cut or extracting details to a linked file. Do not edit or consolidate memory during a diagnostic.
