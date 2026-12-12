#!/usr/bin/env bash
# install.sh — manage skills from this collection in a target project.
#
#   ./install.sh install  <skill> <target-project-dir>
#   ./install.sh update   <skill> <target-project-dir>   # same as install, but requires existing copy
#   ./install.sh diff     <skill> <target-project-dir>   # show drift between collection and installed copy
#   ./install.sh uninstall <skill> <target-project-dir>
#   ./install.sh status   <target-project-dir>           # inspect all installed copies
#   ./install.sh --dry-run install|update|uninstall <skill> <target-project-dir>
#   ./install.sh list
#   ./install.sh agents                                  # list supported agents
#
# Run from a clone of this repo. Copies the whole skill directory (SKILL.md +
# patterns/ + examples/) into the skills directory your agent reads. No network,
# no dependencies beyond bash + coreutils.
#
#   AGENT=claude    (default)  <target>/.claude/skills   ~/.claude/skills
#   AGENT=codex                <target>/.agents/skills   ~/.codex/skills
#   AGENT=cursor               <target>/.cursor/skills   ~/.cursor/skills
#   AGENT=opencode             <target>/.opencode/skills ~/.opencode/skills
#   AGENT=generic              <target>/.agents/skills   ~/.agents/skills
#
# Pass TARGET_SCOPE=user to install into the home directory instead of a project.

set -euo pipefail

unset CDPATH
HERE=$(cd "$(dirname "$0")" && pwd -P)
SKILLS=$(cd "$HERE" && for d in */SKILL.md; do dirname "$d"; done)

usage() { sed -n '2,/^$/p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }

preview=no
if [ "${1:-}" = --dry-run ]; then preview=yes; shift; fi
cmd=${1:-}; skill=${2:-}; target=${3:-}
case "${TARGET_SCOPE:-project}" in
  project) ;;
  user) [ -n "${HOME:-}" ] || { echo "HOME required for user scope" >&2; exit 2; } ;;
  *) echo "TARGET_SCOPE must be project or user" >&2; exit 2 ;;
esac
if [ "$preview" = yes ]; then
  case "$cmd" in install|update|uninstall) ;; *) usage ;; esac
fi

AGENT=${AGENT:-claude}

# Each agent reads skills from its own directory. Project-scoped path first,
# user-scoped second. Adding an agent means adding one row here.
agent_dirs() {
  case "$1" in
    claude)   echo ".claude/skills ${HOME:-}/.claude/skills" ;;
    codex)    echo ".agents/skills ${HOME:-}/.codex/skills" ;;
    cursor)   echo ".cursor/skills ${HOME:-}/.cursor/skills" ;;
    opencode) echo ".opencode/skills ${HOME:-}/.opencode/skills" ;;
    generic)  echo ".agents/skills ${HOME:-}/.agents/skills" ;;
    *) return 1 ;;
  esac
}

dest_root() {
  local dirs project user
  dirs=$(agent_dirs "$AGENT") || {
    echo "unknown AGENT: $AGENT" >&2
    echo "supported: claude codex cursor opencode generic" >&2
    exit 1
  }
  project=${dirs%% *}; user=${dirs#* }
  local selected="$target/$project"
  if [ "${TARGET_SCOPE:-project}" = user ]; then selected="$user"; fi
  local parent
  for parent in "${selected%/*}" "$selected"; do
    if { [ -e "$parent" ] || [ -L "$parent" ]; } && [ ! -d "$parent" ]; then
      echo "expected a directory at $parent" >&2
      return 2
    fi
  done
  echo "$selected"
}

require_skill() {
  [ -n "$skill" ] || usage
  case "$skill" in */*|.|..) echo "expected one skill name" >&2; exit 2 ;; esac
  [ -f "$HERE/$skill/SKILL.md" ] || { echo "unknown skill: $skill"; echo "available:"; echo "$SKILLS" | sed 's/^/  /'; exit 1; }
}
require_target() {
  if [ "${TARGET_SCOPE:-project}" != "user" ]; then
    [ -n "$target" ] && [ -d "$target" ] || { echo "target project dir required (or TARGET_SCOPE=user)"; exit 1; }
    target=$(cd -- "$target" && pwd -P)
  elif [ -n "$target" ]; then
    echo "omit the project path for TARGET_SCOPE=user" >&2
    exit 2
  fi
}

check_destination() {
  if [ -L "$dest" ] || { [ -e "$dest" ] && [ ! -d "$dest" ]; }; then
    echo "expected a regular skill directory at $dest" >&2
    return 2
  fi
}

backup_copy() {
  backup=$(mktemp -d "$root/../skill-backup.XXXXXXXX")
  mv "$dest" "$backup/$skill"
  echo "previous copy: $backup/$skill"
}

case "$cmd" in
  status)
    [ "$#" -le 2 ] || usage
    target=${2:-}
    require_target
    root=$(dest_root)
    result=0
    count=0
    for file in "$HERE"/*/SKILL.md; do
      source_dir=${file%/*}
      dest="$root/${source_dir##*/}"
      if ! check_destination; then
        result=2
        continue
      fi
      [ -d "$dest" ] || continue
      count=$((count + 1))
      if diff -qr "$dest" "$source_dir" >/dev/null; then
        echo "in sync: $dest"
      else
        status=$?
        if [ "$status" = 1 ]; then
          echo "changed: $dest"
          [ "$result" -ne 0 ] || result=1
        else
          echo "unreadable: $dest" >&2
          result=2
        fi
      fi
    done
    echo "$count installed copies checked in $root"
    exit "$result" ;;
  list)
    echo "$SKILLS" ;;
  agents)
    for a in claude codex cursor opencode generic; do
      dirs=$(agent_dirs "$a")
      printf '%-10s project: %-18s user: %s\n' "$a" "${dirs%% *}" "${dirs#* }"
    done ;;
  install|update)
    [ "$#" -le 3 ] || usage
    require_skill; require_target
    root=$(dest_root)
    dest="$root/$skill"
    check_destination
    if [ "$cmd" = "update" ] && [ ! -d "$dest" ]; then
      echo "$skill is not installed at $dest — use install"; exit 1
    fi
    if [ "$cmd" = "install" ] && [ -d "$dest" ]; then
      echo "$skill already installed at $dest — use update (or diff first)"; exit 1
    fi
    if [ "$cmd" = update ]; then
      if diff -qr "$dest" "$HERE/$skill" >/dev/null; then
        echo "in sync"; exit 0
      else
        status=$?
        [ "$status" = 1 ] || exit "$status"
      fi
      if [ "$preview" != yes ] && [ "${CONFIRM_UPDATE:-}" != yes ]; then
        echo "copies differ; review diff, then rerun with CONFIRM_UPDATE=yes" >&2
        exit 1
      fi
    fi
    case "$root/" in "$HERE/$skill/"*) echo "target inside source skill" >&2; exit 2 ;; esac
    if [ "$preview" = yes ]; then echo "would $cmd: $dest"; exit 0; fi
    mkdir -p "$root"
    stage=$(mktemp -d "$root/.stage.XXXXXXXX")
    cp -R "$HERE/$skill" "$stage/new"
    if [ "$cmd" = update ]; then
      backup_copy
    fi
    if ! mv "$stage/new" "$dest"; then
      if [ "$cmd" = update ]; then mv "$backup/$skill" "$dest"; fi
      exit 2
    fi
    rmdir "$stage"
    echo "$cmd complete: $dest"
    echo "collection version: $(git -C "$HERE" rev-parse --short HEAD 2>/dev/null || echo unknown)" ;;
  diff)
    [ "$#" -le 3 ] || usage
    require_skill; require_target
    root=$(dest_root)
    dest="$root/$skill"
    check_destination
    [ -d "$dest" ] || { echo "$skill is not installed at $dest"; exit 1; }
    if diff -ru "$dest" "$HERE/$skill"; then
      echo "in sync"
    else
      status=$?
      echo "(left = installed copy, right = collection)"
      exit "$status"
    fi ;;
  uninstall)
    [ "$#" -le 3 ] || usage
    require_skill; require_target
    root=$(dest_root)
    dest="$root/$skill"
    check_destination
    [ -d "$dest" ] || { echo "$skill is not installed at $dest"; exit 0; }
    if [ "$preview" = yes ]; then echo "would move to backup: $dest"; exit 0; fi
    echo "about to move to backup: $dest"
    if ! read -r -p "confirm [y/N] " ans || [ "$ans" != y ]; then
      echo "aborted"; exit 1
    fi
    backup_copy
    echo "uninstalled $dest" ;;
  *) usage ;;
esac
