#!/usr/bin/env bash
# Publishes a governance report (compliance or architecture) in the project repository,
# in the report's language. Used by .github/actions/{compliance,architecture}.
#   pull_request -> one comment on the PR, updated on every run
#   other events -> one open issue, updated in place (found by any language's title,
#                   and renamed if the language changed)
# Only what a bot wrote is updated: in a public repository anyone can open an issue with that
# title or write the marker, and would keep the right to edit the report afterwards.
# Args: path of report.md (publish.json, written by the evaluator, sits next to it, with
# the marker that identifies this kind of report and the issue titles).
# Env: GH_TOKEN, REPO, EVENT, PR (pull requests), RUN_URL.
set -euo pipefail

report="$1"
texts="$(dirname "$report")/publish.json"
marker="$(jq -r .marker "$texts")"
title="$(jq -r .issue_title "$texts")"
max=60000 # GitHub limits comment and issue bodies to 65536 characters

body="$(mktemp)"
if [ "$(wc -c <"$report")" -gt "$max" ]; then
  head -c "$max" "$report" >"$body"
  printf '\n\n%s\n' "$(jq -r .truncated "$texts")" >>"$body"
else
  cp "$report" "$body"
fi
printf '\n\n---\n%s\n' "$(jq -r .run_link "$texts" | sed "s|RUN_URL|$RUN_URL|")" >>"$body"

if [ "$EVENT" = "pull_request" ] && [ -n "${PR:-}" ]; then
  id="$(gh api "repos/$REPO/issues/$PR/comments" --paginate \
    --jq ".[] | select(.body | startswith(\"$marker\")) | select(.user.type == \"Bot\") | .id" | head -n 1)"
  if [ -n "$id" ]; then
    gh api -X PATCH "repos/$REPO/issues/comments/$id" -F "body=@$body" >/dev/null
    echo "updated comment $id on PR #$PR"
  else
    gh api "repos/$REPO/issues/$PR/comments" -F "body=@$body" >/dev/null
    echo "commented on PR #$PR"
  fi
else
  titles="$(jq -c '.issue_titles | split("\n")' "$texts")"
  number="$(gh api "repos/$REPO/issues?state=open&per_page=100" --paginate \
    --jq ".[] | select(.user.type == \"Bot\" and (.pull_request | not))
          | select(.title as \$t | $titles | index(\$t)) | .number" | head -n 1)"
  if [ -n "$number" ]; then
    gh issue edit "$number" --repo "$REPO" --title "$title" --body-file "$body" >/dev/null
    echo "updated issue #$number"
  else
    gh issue create --repo "$REPO" --title "$title" --body-file "$body"
  fi
fi
