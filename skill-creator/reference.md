# Skill Frontmatter & Behavior Reference

**Snapshot:** 2026-12-30, from https://code.claude.com/docs/en/skills (frontmatter reference + invocation control + lifecycle sections).
**Staleness policy:** this snapshot is pinned. If the date above is >90 days old, warn and continue — do not update it as a side effect of building a skill. The `spec-drift` CI workflow compares the complete upstream field set weekly. The 90-day review also rechecks field semantics, limits, and lifecycle behavior; update via a reviewed PR (or when a user explicitly asks).

## Frontmatter fields (all optional)

| Field | Use |
|-------|-----|
| `name` | Command name. In a personal or project skill directory, `name` sets the command shown in the `/` menu and typed to invoke the skill (unless another command already uses it); the directory name also invokes it. In a plugin skill, `name` replaces the directory as the last command segment (`/my-plugin:<name>`). Not supported in `.claude/commands/` files, whose command comes from the file name. |
| `description` | What the skill does + when to use it. Claude matches requests against this. Combined with `when_to_use`, truncated at 1,536 chars in the listing; put the key use case first. If omitted, first paragraph of the body is used. |
| `when_to_use` | Extra trigger phrases/examples, appended to description in the listing (counts toward the same cap). |
| `argument-hint` | Autocomplete hint, e.g. `[issue-number]` or `[filename] [format]`. |
| `arguments` | Named positional args for `$name` substitution. Space-separated string or YAML list; names map to positions in order. |
| `disable-model-invocation` | `true` = only the user can invoke. Removes the description from Claude's context entirely (no ambient cost), prevents preloading into subagents, and (v2.1.196+) blocks scheduled-task invocation. Default `false`. Boolean fields also accept `yes`/`no`, `on`/`off`, and `1`/`0` in current Claude Code. |
| `user-invocable` | `false` = hidden from the `/` menu, and typing `/name` does not run it; Claude-only background knowledge. Default `true`. |
| `allowed-tools` | Tools pre-approved (no permission prompt) for the invoking turn. A grant, **not** a restriction — everything else stays callable under normal permissions. Scope tightly: `Bash(git add *)`. Workspace trust does not gate the grant, so review project skills before running Claude Code in a repository. |
| `disallowed-tools` | Tools whose calls are denied while active (e.g. `AskUserQuestion` for autonomous loops). Lasts for the rest of the turn, or applies to the subagent with `context: fork`. |
| `model` | Model for the turn when the user runs `/name`. When Claude invokes the skill, the session keeps its model. With `context: fork`, sets the subagent's model. Same values as `/model`, or `inherit`. |
| `effort` | Effort override: `low`/`medium`/`high`/`xhigh`/`max`. Default: inherits session. |
| `context` | `fork` = run in an isolated subagent that cannot see the conversation; skill body becomes the prompt. Only for explicit tasks — guidelines-only content returns nothing useful. |
| `agent` | Subagent type when `context: fork` (`Explore`, `Plan`, `general-purpose`, or custom from `.claude/agents/`). Default `general-purpose`. Explore/Plan skip CLAUDE.md for a smaller context. |
| `background` | With `context: fork`, `true` runs the subagent in the background (default); `false` waits for its result in the invoking turn and keeps the full tool set, which background subagents do not get. Requires Claude Code v2.1.218+. |
| `hooks` | Hooks scoped to the skill's lifecycle. |
| `paths` | Glob patterns, relative to the primary working directory; auto-load only when working on matching files. |
| `shell` | `bash` (default; `powershell` on Windows without Git Bash) or `powershell` for `` !`cmd` `` injection. |
| `metadata` | Free-form YAML map for tooling-defined string metadata. Claude Code accepts it but does not act on it. |
| `license` | License name or reference from the portable Agent Skills specification. Claude Code accepts it but does not act on it. |
| `compatibility` | Environment requirements, up to 500 characters, from the portable Agent Skills specification. Claude Code accepts it but does not act on it. |

## String substitutions in the body

| Variable | Expands to |
|----------|-----------|
| `$ARGUMENTS` | Full argument string as typed. If no placeholder in the body receives an argument, args are appended as `ARGUMENTS: <value>`. |
| `$ARGUMENTS[N]` / `$N` | Nth argument, 0-based, shell-style quoting (`"hello world"` = one arg). `$0` is the first, in `.claude/commands/` files too. With no matching argument, the placeholder stays as literal text. |
| `$name` | Named arg declared in `arguments:` frontmatter. Expands to an empty string when the argument is missing. |
| `${CLAUDE_SESSION_ID}` | Current session ID. |
| `${CLAUDE_EFFORT}` | Active effort level (`low`/`medium`/`high`/`xhigh`/`max`) — adapt instructions to it. |
| `${CLAUDE_SKILL_DIR}` | Directory containing SKILL.md — use for bundled scripts so paths survive install location. |
| `${CLAUDE_PROJECT_DIR}` | Project root (v2.1.196+; also works inside `allowed-tools` rules). |
| `${CLAUDE_PLUGIN_ROOT}` / `${CLAUDE_PLUGIN_DATA}` | Plugin skills only: the plugin's install directory, and its data directory that survives updates. |

Escape a literal dollar with backslash: `\$1.00`.

To run a bundled script without a permission prompt, use the same quoted path in the body and the grant: `allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/check.py" *)`.

## Dynamic context injection

`` !`command` `` at line start (or after whitespace), or a fenced ```` ```! ```` block for multi-line, runs **before** Claude sees the skill and is replaced by its output. Preprocessing, not model-executed. Disabled repo-wide by `disableSkillShellExecution`.

- **Failure aborts the skill.** Any non-zero exit stops the whole invocation and Claude never sees the body. Search and comparison commands may exit 1. Give other commands a fallback, e.g. `|| true`.
- **Commands never prompt.** Outside auto mode, one that is not already allowed aborts the skill. Grant it in `allowed-tools`.
- **Examples run too.** In `SKILL.md`, an inline example inside a normal code fence or code span still executes (checked on v2.1.358). Keep examples in a reference file. Only text directly before the `!`, as in ``KEY=!`cmd` ``, stops it.
- stderr is included in the output, and each command has the Bash tool's default 2-minute timeout.

## Invocation × context loading

| Frontmatter | User invokes | Claude invokes | Context cost |
|--------------|--------------|----------------|--------------|
| (default) | Yes | Yes | Description always in context; body loads on invocation |
| `disable-model-invocation: true` | Yes | No | **Nothing** in context until the user invokes |
| `user-invocable: false` | No | Yes | Description always in context; body loads on invocation |

The skill listing has a context budget (~1% of the context window; least-used skills lose their descriptions first when it overflows). `/doctor` estimates the listing's cost and `/skill-doctor` (v2.1.252+) shows each skill's cost and use. `skillOverrides` in settings can force a skill to `name-only` or `off` without editing its file.

## Lifecycle notes that change how you write skills

- Once invoked, the rendered body stays in context for the rest of the session and is not re-read — write **standing instructions**, not one-time steps. Re-invocation with identical content is deduped (v2.1.202+).
- After auto-compaction, each invoked skill is re-attached with its first 5,000 tokens, under a 25,000-token shared budget, most-recent first — huge skills lose their tails, so put key rules first; re-invoke after compaction if a skill matters.
- Keep SKILL.md under 500 lines; supporting files in the skill directory (templates, examples, reference docs, scripts) load only when needed. Reference them from SKILL.md so Claude knows they exist.
- `.claude/commands/` files still work and take the same frontmatter, but skills are the recommended form (directory + supporting files). If a command and skill share a name, the skill wins.
- If the frontmatter YAML does not parse, the body still loads with empty metadata: `/name` works but Claude cannot match the description. `claude plugin validate <skills-directory>` (v2.1.233+) finds these files.
