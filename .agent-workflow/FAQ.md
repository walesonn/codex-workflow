# Codex Disciplined Workflow — FAQ

## What is this?

It is a fixed, human-gated pipeline:

```text
recap -> plan -> approval -> execute -> retest -> review -> changelog -> complete
```

Every source change must be named in an approved plan, independently retested,
and independently reviewed. Failed or blocked verification never passes.

## How do I start?

Use `$workflow-init existing` or `$workflow-init new` once. Then fill in real
commands in `.agent-workflow/project-profile.json`; unknown commands are `null`
by design and verification will be blocked until the project profile is complete.

Use `$workflow-plan <task>`, inspect the resulting `plan.md`, and approve the
specific run before using `$workflow-execute <run-id>`.

## What is the approval gate?

The Files table in `plan.md` is extracted into `approved_files`. The guard blocks
Execute writes outside that set. A vague prior message is not approval; approval
must name the run.

## What are Retest and Review?

Retest runs configured checks and returns `pass`, `fail`, or `blocked`. Review
reads the plan, diff, tests, and criteria and returns `pass` or
`repair-required`. Neither phase may repair code. A repair always starts a new
plan and approval.

## How does Codex enforcement work?

`AGENTS.md` carries durable instructions, `.codex/agents/` defines phase roles,
`.codex/skills/` coordinates runs, and `.codex/hooks.json` registers the guard
and audit hooks. Review project hooks with `/hooks`; Codex requires trust review
for non-managed hooks. The sandbox is a supporting boundary, not a replacement
for plan-scope enforcement.

## What is protected?

Destructive and remote Git commands, `rm -rf`, `sudo`, shell-piped installers,
secret reads, writes during read-only phases, writes outside `approved_files`,
and writes outside the current changelog are blocked or refused. Pre-existing
worktree changes are preserved.

## What does blocked mean?

Blocked means required verification could not run, such as a missing configured
test command or unavailable safe dev server. It never counts as pass.

## How does monorepo mode work?

`$workflow-mono-init` discovers child workflow installs and records dependencies.
The parent creates one approval gate, then drives children in topological order.
Only one child is active at a time; failed or blocked children halt downstream
work and require a new parent plan.
