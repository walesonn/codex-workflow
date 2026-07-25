---
name: workflow-plan
description: Create a recap and approval-ready Codex workflow plan, then stop.
---

# Workflow Plan

Argument: the exact user task. Require an initialized
`.agent-workflow/project-profile.json` with a non-`unset` mode.

Create a UTC run ID (`YYYYMMDDTHHMMSSZ-<short-random-suffix>`), create its run
directory, snapshot read-only Git state, and write the exact task to `task.md`.
Write schema-valid state with `phase: recap`, `status: running`, empty
`approved_files`, the task path, and repository root. Point
`.agent-workflow/current-run` at the run.

Invoke the `workflow-recap` custom agent and persist its unmodified response to
`recap.md`. Set phase to `plan`, invoke `workflow-plan`, and persist its response
to `plan.md`. Extract every path from the plan Files table into
`approved_files`, then set `phase: approval` and
`status: awaiting-human-approval`.

Show the complete plan and acceptance criteria, then stop. Do not invoke
`workflow-execute`, edit source files, infer approval, or claim implementation.
Tell the user to inspect the named plan and approve that exact run before using
`$workflow-execute <run-id>`.
