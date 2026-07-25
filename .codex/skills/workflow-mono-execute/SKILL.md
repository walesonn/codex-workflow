---
name: workflow-mono-execute
description: Execute an approved monorepo plan child-by-child with independent verification.
---

# Monorepo Execute

Require the named parent run to be `mono: true`, phase `approval`, and status
`awaiting-human-approval`. Ask for one explicit approval naming the complete
parent run. Set parent execute state and snapshot parent and child Git state.

For each child in recorded dependency order, skip only children already passed:
set `active_child`, set child execute state, invoke child execute/retest/review/
changelog with child-root context, and update the ledger. A failed or blocked
child stops the parent; downstream children never start. A repair requires a new
parent plan and approval. When every touched child passes, invoke
`workflow-mono-changelog`, confirm it exists, clear `active_child`, and mark the
parent complete and passed.

Never commit, push, deploy, publish, roll back automatically, or cross a child
approved-file boundary.
