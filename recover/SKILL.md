---
name: recover
description: Scan for orphaned worktrees and stale branches after crashes or abandoned sessions. Offers safe cleanup options.
---
<!-- x-source: agent-workspace/skills/recover/SKILL.md @ 6d887301fc5c -->

# /recover — Worktree & Branch Cleanup

Scan for orphaned worktrees, stale branches, and partial work left behind by crashed or abandoned Claude Code sessions. Read-only by default — reports findings and waits for approval before cleanup.

**Invocation:** deliberately model-invocable — scanning is read-only. Every cleanup action is gated on explicit user approval.

## When to Use

- After a system crash or forced session termination
- When parallel session hooks warn about stale processes
- When you find commits on unknown branches
- Periodic hygiene (monthly or after heavy parallel work)

## Instructions

### 0. Detect the default branch

Don't assume `main`. Resolve it once and use it everywhere below:

```bash
git rev-parse --git-dir >/dev/null 2>&1 || { echo "not a git repository — nothing to recover"; exit 0; }
DEFAULT=$(git symbolic-ref -q refs/remotes/origin/HEAD) || DEFAULT=
if [ -n "$DEFAULT" ]; then
  BASE=$(git rev-parse --verify "$DEFAULT^{commit}") || BASE=
else
  BASE=
fi
```

Use the full cached ref and commit. If absent or stale, report the gap. Use a verified
project default supplied by the user or documented in the project when available.
Without a verified base, skip base-dependent decisions. Never guess `main`, query the
network automatically or treat a failed Git command as evidence of a clean workspace.

Verify the default ref resolves to a commit. Compare local and remote-tracking tips if both exist. Set BASE to the verified full commit before using it below. If the base is missing, uncertain or behind a conflicting tip, report the ambiguity and skip cleanup until resolved. Never treat a failed comparison as an empty result.

### 1. List all worktrees

```bash
git worktree list --porcelain -z
```

Parse NUL-delimited fields and records, preserving whitespace. Identify:
- **Recently touched worktrees:** files or `.git` metadata modified in the last hours —
  treat as *possibly live*. `git worktree list` cannot tell whether a session is actually
  running; without a lock/heartbeat file or process evidence, classify as **unknown
  activity** and never as orphaned.
- **Candidate-orphaned worktrees:** no recent modification and no activity signal — proceed
  to inspection, still gated on user approval before any cleanup.
- **Stale entries:** git tracks a worktree but the directory is gone.

### 2. Inspect orphaned worktrees

Set `worktree` to the exact path from the listing. Exclude the main checkout, current session, locked worktrees and uncertain activity from removal. Count ignored files as local data. Summarize counts without printing their contents. A blank branch means detached HEAD. Record the full commit and check its reachability. Keep detached or unreadable worktrees on hold until their contents and commit are accounted for.

For each candidate-orphaned worktree:

```bash
git --no-optional-locks -C "$worktree" status --porcelain -z --untracked-files=all --ignored=matching
git -C "$worktree" branch --show-current
git -C "$worktree" rev-parse HEAD
if [ -n "$BASE" ]; then git -C "$worktree" log --oneline "$BASE"..HEAD; fi
```

If the base is unknown or any inspection fails, report UNKNOWN and hold. Otherwise classify each as:
- **CLEAN:** no unmerged commits, no local data. Any ignored file means it is not CLEAN. Still check activity and approval
- **HAS COMMITS:** unmerged commits exist — needs a merge decision, unless step 3 shows the branch LANDED
- **HAS CHANGES:** uncommitted work — needs a save decision
- **BOTH:** unmerged commits AND uncommitted changes — needs careful handling

### 3. List stale branches and stashes

```bash
git for-each-ref --sort=-committerdate --format='%(refname:short) %(committerdate:relative) %(subject)' refs/heads/
git stash list
```

Git calls a squash-merged branch unmerged. Sort the unmerged branches by whether their combined change is already in the base:

```bash
patch_ids() { git patch-id --verbatim | cut -d' ' -f1; }
git for-each-ref --no-merged="$BASE" --format='%(refname)' refs/heads/ | while read -r ref; do
  fork=$(git merge-base "$BASE" "$ref") || fork=
  change=
  [ -z "$fork" ] || change=$(git diff --binary --full-index "$fork" "$ref" | patch_ids)
  if [ -n "$change" ] && git log -p --binary --full-index "$fork..$BASE" | patch_ids | grep -qx "$change"
  then echo "LANDED $ref"; else echo "UNMERGED $ref"; fi
done
```

This needs `BASE` from step 0 and Git 2.39+; older versions show everything as UNMERGED. A branch that gained commits after its squash merge stays UNMERGED.

Classify:
- **MERGED:** reachable from the verified base — check checkout and activity before proposing deletion
- **LANDED:** squash-merged — propose deletion, never a merge or cherry-pick
- **STALE:** UNMERGED, last commit >7 days ago — flag for review
- **ACTIVE:** UNMERGED, recent commits — leave alone

Report stashes as unsaved work. Never drop them during cleanup.

### 4. Check for prunable git state

```bash
git worktree prune --dry-run --verbose
git worktree list --porcelain | sed -n 's/^HEAD //p' | sort -u | while read -r commit; do
  [ -n "$(git for-each-ref --contains "$commit" refs/heads/ refs/remotes/ refs/tags/)" ] || echo "AT RISK $commit"
done
```

An AT RISK commit is on no branch or tag, so pruning or removing its worktree loses it. This includes entries whose directory is already gone. Make saving it the first proposed action: `git branch recovered-<short-hash> <commit>`.

### 5. Report

```
RECOVER — [DATE]

WORKTREES:
- Active: [N]
- Orphaned: [N]
  - [path] — [status] — [branch] — [last commit]
- Stale entries: [N]

BRANCHES:
- Merged (review required): [list]
- Landed by squash merge (review required): [list]
- Stale (>7 days, not merged): [list]
- Active: [list]

STASHES: [list]

PROPOSED ACTIONS:
1. [action] — [target] — [reason]

OVERALL: [CLEAN / N items need attention]
```

### 6. Cleanup (with approval only)

**Only proceed when explicitly approved.** Immediately before each action recheck activity, lock, full tip, base, branch, status including ignored files and the exact set of affected paths. Cancel on any difference or failure. Skip branches checked out anywhere. Never force worktree removal. For bulk prune repeat the dry run and require approval covering every entry. Options:
- Remove orphaned worktree (CLEAN, not AT RISK) with the guarded command below
- Merge unmerged commits: `git merge <branch> --no-ff`
- Cherry-pick specific commits: `git cherry-pick <hash>`
- Delete merged branches: `git branch -d <branch>`
- Delete landed branches: rerun the step 3 check, record the tip hash in the report, then `git branch -D <branch>`
- Delete stale branches (confirmed discard): `git branch -D <branch>`
- Prune stale entries: rerun the step 4 check and save every AT RISK commit to a branch, then `git worktree prune`
- Prune remote refs only when explicitly requested. First review `git remote prune origin --dry-run` and obtain approval for the exact list before `git remote prune origin`.

`git worktree remove` deletes ignored files such as `.env.local` without warning, even without `--force`. Always remove through this check:

```bash
left=$(git --no-optional-locks -C "$worktree" status --porcelain --untracked-files=all --ignored=matching) || left=UNREADABLE
if [ -z "$left" ]; then git worktree remove "$worktree"; else printf 'KEPT %s\n%s\n' "$worktree" "$left"; fi
```

For a KEPT worktree, name the files and ask about them. General approval to clean up does not cover them.

## Design Principles

- **Read-only by default.** Report, wait for approval.
- **Preserve work.** Default to merge/cherry-pick over discard.
- **Honest about liveness.** A worktree with recent activity is **unknown**, not orphaned —
  never remove one without a positive orphan signal and user approval.
- **Specific.** Show exact commit hashes, file lists, branch names.
- **Report gaps.** An incomplete scan is never a clean bill of health.
