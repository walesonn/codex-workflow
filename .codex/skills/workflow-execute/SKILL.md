---
name: workflow-execute
description: Execute a named approved workflow run through retest, review, and changelog.
---

# Workflow Execute

Argument: a run ID. Fail safely if state is missing. Require
`phase: approval` and `status: awaiting-human-approval`. Ask the human to
explicitly confirm approval for this exact run ID; a vague earlier message is
not approval.

After approval, set `phase: execute`, `status: running`, and `approved_at`, then
snapshot Git status and diff. Invoke `workflow-execute` and save its response as
`execution.md`. Independently record changed files and set phase to `retest`.

Invoke `workflow-retest` and save exactly its JSON as `retest.json`. A `fail`
verdict moves the run to `repair`, writes `repair.md`, and stops. A `blocked`
verdict sets status `blocked` and stops. Never write a success changelog in
either case.

On pass, set phase `review`, invoke `workflow-review`, and save `review.md`. A
`repair-required` review moves to `repair` and stops. On review pass, set phase
`changelog`, compute and store `changelog_file`, invoke
`workflow-changelog`, confirm the file exists, then set phase `complete`, status
`passed`, and `completed_at`.

Never skip Retest, Review, or Changelog. Never commit, push, deploy, publish, or
modify files outside the approved plan. Credentials, if required for browser
smoke tests, are ephemeral and never written to state or reports.
