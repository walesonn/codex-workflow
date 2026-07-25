---
name: workflow-resume
description: Inspect a workflow run and resume only its safe next action.
---

# Workflow Resume

Inspect the named run state, reports, and current Git state. Do not edit source
merely to resume.

- Awaiting approval: display the plan and require approval for that run.
- Repair: create a new repair plan through `$workflow-plan`, citing failures;
  never reuse the old approval.
- Blocked: identify the exact missing prerequisite and ask for the minimum user action.
- Interrupted in recap, plan, retest, review, or changelog: continue only that
  phase after confirming no source changed since the stored snapshot; otherwise
  return to planning.
- Passed: summarize evidence and make no changes.
