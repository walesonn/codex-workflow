---
name: workflow-mono-init
description: Initialize parent orchestration over child Codex workflow installs.
---

# Monorepo Init

Argument must be `new` or `existing`. Discover immediate child directories with
their own non-unset `.agent-workflow/project-profile.json`. Do not install into
children from the parent. Create missing parent scaffolding, preserve existing
content, and create `mono.yml` only when absent.

Ask the user to confirm or supply dependency edges, reject cycles, and report
children, stacks, edges, and missing profiles. Never overwrite `mono.yml`, child
profiles, requirements, architecture, or user files without explicit approval.
