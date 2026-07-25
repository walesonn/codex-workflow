---
name: workflow-mono-plan
description: Create a dependency-ordered approval-ready monorepo workflow plan.
---

# Monorepo Plan

Require a non-empty `.agent-workflow/mono.yml`. Create a UTC parent run ID with
`-mono-`, snapshot the parent Git state, write the exact task, and create
schema-valid parent state with `mono: true`, empty `approved_files`, and no
active child.

Invoke `workflow-mono-recap`. Determine touched children from the task, reject
cycles, and topologically sort them. For each touched child, create a child run,
write its scoped task, invoke child `workflow-recap` and `workflow-plan`, and
persist their responses. Extract child-relative approved files into child state
and record the ledger. Invoke `workflow-mono-plan` with all child plans.

Set parent phase to approval and status to awaiting-human-approval. Show the
complete integrated plan, dependency order, child Files tables, and acceptance
criteria. Stop and require one explicit approval naming the parent run before
`$workflow-mono-execute`.
