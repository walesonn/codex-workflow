---
name: workflow-mono-resume
description: Inspect a monorepo run and resume only its safe next action.
---

# Monorepo Resume

Inspect parent state, child ledger, reports, and Git state without editing
source. Awaiting approval displays the integrated plan and requires approval.
Repair creates a new parent plan scoped to the failed child and untouched
downstream children; passed children are not retouched. Blocked names the exact
missing prerequisite. An interrupted active child resumes only after confirming
no unexpected source changes. A passed parent is summarized without changes.
