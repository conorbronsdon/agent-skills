#!/usr/bin/env python3
"""Compare two committed tips in the current repository without changing Git state."""
import argparse
import json
import os
import re
import subprocess
import sys


def git(*args):
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
    return subprocess.run(['git', '--no-pager', *args], check=True, env=env,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE).stdout


def commit(ref):
    return git('rev-parse', '--verify', '--end-of-options', ref + '^{commit}').strip().decode()


def changes(base, tip):
    """Index a rename by both paths. Git's raw -z format leaves unusual names intact."""
    fields = iter(git('diff', '--raw', '--no-relative', '-z', '--no-abbrev', '--find-renames',
                      '--no-ext-diff', '--no-textconv', '--ignore-submodules=none',
                      base, tip, '--').split(b'\0'))
    result = {}
    for record in fields:
        if not record:
            break
        oldmode, mode, old, new, status = record[1:].decode().split()
        source = os.fsdecode(next(fields))
        dest = os.fsdecode(next(fields)) if status[0] in 'RC' else source
        change = dict(status=status, source=source, dest=dest, oldmode=oldmode,
                      mode=mode, old=old, new=new)
        for path in {source, dest}:
            result.setdefault(path, []).append(change)
    return result


def ranges(change):
    """Return (start, end) base offsets per hunk, using the diff settings git merge uses."""
    patch = git('diff', '--no-color', '--no-ext-diff', '--no-textconv', '--unified=0', '--inter-hunk-context=0',
                '--diff-algorithm=histogram', '--no-indent-heuristic', change['old'], change['new'])
    spans = []
    for start, count in re.findall(rb'^@@ -(\d+)(?:,(\d+))? \+', patch, re.M):
        line, size = int(start), int(count or 1)
        first = line - 1 if size else line
        spans.append((first, first + size))
    return spans


def intersects(left, right):
    """Ranges that only touch count too: Git reports edits to neighbouring lines as a conflict."""
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i][1] < right[j][0]:
            i += 1
        elif right[j][1] < left[i][0]:
            j += 1
        else:
            return True
    return False


def classify(left, right):
    if left == right:
        return 'identical'
    if len(left) != 1 or len(right) != 1:
        return 'structural'
    a, b = left[0], right[0]
    if any(c['status'] != 'M' or c['mode'] != c['oldmode'] or
           not c['mode'].startswith('100') for c in (a, b)):
        return 'structural'
    lspans, rspans = ranges(a), ranges(b)
    if not lspans or not rspans:
        return 'unresolved'
    return 'overlapping' if intersects(lspans, rspans) else 'disjoint'


def compare(left, right):
    left, right = commit(left), commit(right)
    bases = git('merge-base', '--all', left, right).decode().splitlines()
    if len(bases) != 1:
        raise ValueError('expected one common ancestor, found %d' % len(bases))
    base = bases[0]
    a, b = changes(base, left), changes(base, right)
    shared = []
    for path in sorted(a.keys() & b.keys()):
        shared.append(dict(path=path, classification=classify(a[path], b[path]),
                           left=a[path], right=b[path]))
    return dict(scope='committed tips only', base=base, left=left, right=right,
                shared=shared, left_paths=len(a), right_paths=len(b))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('left')
    parser.add_argument('right')
    args = parser.parse_args()
    try:
        report = compare(args.left, args.right)
    except (OSError, subprocess.CalledProcessError, ValueError, StopIteration) as error:
        print(json.dumps(dict(error=str(error), status='unresolved')))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
