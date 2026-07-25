# Codex Disciplined Workflow

Use the Codex workflow skills in this repository for changes that should be
human-gated and independently verified.

The durable workflow state lives in `.agent-workflow/`. Read
`.agent-workflow/instructions.md` before participating in any workflow phase.

The normal sequence is:

1. `$workflow-init new|existing` once per repository.
2. `$workflow-plan <task>` to create a recap and approval-ready plan.
3. The human reviews `.agent-workflow/runs/<run-id>/plan.md` and explicitly
   approves that named run.
4. `$workflow-execute <run-id>` only after approval.
5. Retest, independent review, and changelog are mandatory on successful runs.

Never infer approval from a vague conversation message. Never commit, push,
reset, restore, clean, deploy, publish, alter credentials, or edit files outside
the approved plan. Preserve pre-existing worktree changes.

Codex custom agents under `.codex/agents/` define the phase roles. Skills under
`.codex/skills/` coordinate state transitions and persistence. Hooks under
`.codex/hooks/` enforce destructive-command and write-scope policy; keep the
project trusted and review the hooks with `/hooks` before use.
