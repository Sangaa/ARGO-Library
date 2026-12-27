#!/bin/sh
# Which files does a push range (before..after) hold when main was merged into the branch first?
# Self-contained: builds a throwaway repository in a temp folder. Exit 0 only if every arm behaves as stated.
set -eu
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT; cd "$d"
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
git init -q -b main; mkdir notes tests; echo 0 > notes/a; git add .; git commit -qm base
git switch -qc side; echo 1 > notes/b; git add .; git commit -qm n1; before=$(git rev-parse HEAD)
git switch -q main; echo x > tests/t; git add .; git commit -qm "main changes tests"
git switch -q side; echo 2 > notes/c; git add .; git commit -qm n2; plain=$(git rev-parse HEAD)
git merge -q --no-edit main; merged=$(git rev-parse HEAD)
a=$(git diff --name-only "$before" "$plain" | tr '\n' ' ')
b=$(git diff --name-only "$before" "$merged" | tr '\n' ' ')
p=$(git diff --name-only "main...$merged" | tr '\n' ' ')
echo "push range, main not merged: $a"
echo "push range, main merged:     $b"
echo "pull request view (main...): $p"
[ "$a" = "notes/c " ]; [ "$b" = "notes/c tests/t " ]; [ "$p" = "notes/b notes/c " ]
git merge-tree --write-tree main "$plain" >/dev/null
echo "the stale branch still merges into main without a conflict"
