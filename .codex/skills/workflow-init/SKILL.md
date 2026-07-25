---
name: workflow-init
description: Initialize the Codex disciplined workflow for a new or existing repository.
---

# Workflow Init

Run only when the user explicitly asks to initialize the workflow. The argument
must be `new` or `existing`; ask if it is absent.

Create missing `.agent-workflow/` directories and preserve all existing content.
For `existing`, inspect manifests, lockfiles, CI, test locations, instruction
files, service definitions, and Git state. Write
`.agent-workflow/project-profile.json` from observed facts only; unknown
commands must be `null`, never guessed or run. For `new`, create the requirements
template when absent and record `mode: new`.

Create `runs/README.md` and `changelog/README.md` only when absent. Do not
implement application code and never overwrite requirements, architecture,
project-profile, or user files without explicit approval. Report created files
and unknowns.
