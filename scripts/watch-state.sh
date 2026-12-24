#!/usr/bin/env bash
# State of the watchers (items already seen), kept in the branch `watch-state` and not in main,
# so main stays protected: only the two JSON files live there, one per module.
#   bash scripts/watch-state.sh load compliance   # branch -> modules/compliance/watch-state.json
#   bash scripts/watch-state.sh save compliance   # the file -> one commit in the branch
# A module without saved state starts from zero: the next run seeds its sources in silence.
set -euo pipefail
cd "$(dirname "$0")/.."

action="${1:-}" module="${2:-}"
branch=watch-state
[[ "$action" =~ ^(load|save)$ && "$module" =~ ^(compliance|architecture)$ ]] || {
  echo "usage: watch-state.sh load|save compliance|architecture" >&2; exit 2; }
file="modules/$module/watch-state.json"

# Prints the commit the branch points to, or nothing if it does not exist yet. Any other
# failure (network, permissions) stops the run: it must never look like an empty state.
tip() {
  local rc=0
  git ls-remote --exit-code --heads origin "refs/heads/$branch" >/dev/null || rc=$?
  [ "$rc" -eq 2 ] && return 0
  [ "$rc" -eq 0 ] || return "$rc"
  git fetch -q origin "refs/heads/$branch" || return
  git rev-parse FETCH_HEAD
}

if [ "$action" = load ]; then
  parent="$(tip)"
  if [ -n "$parent" ] && git cat-file -e "$parent:$module.json" 2>/dev/null; then
    git show "$parent:$module.json" > "$file"
    echo "loaded $module state from $branch"
  else
    rm -f "$file"
    echo "no saved $module state: this run only seeds the sources"
  fi
  exit 0
fi

[ -s "$file" ] || { echo "$file is missing: nothing to save" >&2; exit 1; }
blob="$(git hash-object -w "$file")"
export GIT_INDEX_FILE
GIT_INDEX_FILE="$(mktemp -u)"
trap 'rm -f "$GIT_INDEX_FILE"' EXIT
for attempt in 1 2 3; do # the other watcher may push in between: build on the new tip
  parent="$(tip)"
  if [ -n "$parent" ]; then git read-tree "$parent"; else git read-tree --empty; fi
  git update-index --add --cacheinfo "100644,$blob,$module.json"
  tree="$(git write-tree)"
  if [ -n "$parent" ] && [ "$tree" = "$(git rev-parse "$parent^{tree}")" ]; then
    echo "$module state unchanged"; exit 0
  fi
  commit="$(git commit-tree "$tree" ${parent:+-p "$parent"} -m "chore(watch): update $module watch state")"
  if git push -q origin "$commit:refs/heads/$branch"; then
    echo "saved $module state in $branch"; exit 0
  fi
  echo "push rejected (attempt $attempt)" >&2
done
exit 1
