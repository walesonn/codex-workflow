# Codex Disciplined Workflow

A Codex-native, human-gated delivery workflow based on:

```text
Recap -> Plan -> Human Approval -> Execute -> Retest -> Review -> Changelog
```

The workflow keeps durable state in `.agent-workflow/` and uses Codex-native
surfaces for the agent layer:

- `AGENTS.md` for repository-level rules;
- `.codex/agents/` for phase-specific custom agents;
- `.codex/skills/` for workflow commands and orchestration;
- `.codex/hooks.json` plus `.codex/hooks/` for guard and audit hooks.

## Install into another project

Run this inside the repository that should receive the workflow:

```bash
curl -fsSL https://raw.githubusercontent.com/walesonn/codex-workflow/main/install.sh | bash
```

Or clone this repository and run:

```bash
./install.sh /path/to/your/repo
./install.sh /path/to/your/repo --dry-run
```

The installer is idempotent. It copies missing Codex agents, skills, hooks, and
workflow state; merges the workflow section into `AGENTS.md`; and preserves
existing project configuration. It creates backups before changing an existing
`AGENTS.md`, `.codex/config.toml`, or `.codex/hooks.json`.

After installation, open the target repository as a trusted Codex project and
review the hooks with `/hooks` before relying on enforcement.

## Use

The workflow commands are Codex skills. Ask Codex to run them with the skill
name and arguments, for example:

```text
Use $workflow-init existing
Use $workflow-plan "Implement a clear task"
Review .agent-workflow/runs/<run-id>/plan.md
Use $workflow-execute <run-id> only after I explicitly approve that run
Use $workflow-status <run-id>
```

For a greenfield project, use `$workflow-init new`, complete
`.agent-workflow/requirements/requirements.md`, then create and approve an
architecture-aware plan.

The workflow uses phase-specific Codex agents. Hooks prevent writes during
read-only phases, restrict Execute writes to files approved in the plan, block
destructive Git commands, protect secret paths, and record tool events per run.

## Repository layout

```text
AGENTS.md
.codex/
  agents/       phase-specific custom agents
  hooks/        enforcement and audit scripts
  hooks.json    Codex lifecycle hook registration
  skills/       workflow command skills
.agent-workflow/
  instructions.md
  config.yml
  run-state.schema.json
  mono-run-state.schema.json
  requirements/
  architecture/
  tests/
  changelog/
  runs/
```

The `.agent-workflow/` state model is intentionally agent-neutral so the same
run artifacts can be inspected by humans, CI, Claude Code, or Codex.
