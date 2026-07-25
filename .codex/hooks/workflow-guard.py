#!/usr/bin/env python3
"""Fail-safe Codex PreToolUse guard for the disciplined workflow."""

from __future__ import annotations

import json
import os
from pathlib import Path

from workflow_common import (
    absolute_path,
    deny,
    destructive_command,
    effective_scope,
    event_input,
    event_tool_name,
    is_protected,
    path_candidates,
    project_dir_for,
    run_artifact,
    scope_relative,
    secret_read_command,
)


def main() -> None:
    from workflow_common import read_event

    event = read_event()
    cwd = Path(str(event.get("cwd") or os.getcwd())).resolve()
    project = project_dir_for(str(cwd))
    tool = event_tool_name(event)
    args = event_input(event)

    command = args.get("command", "") if isinstance(args.get("command", ""), str) else ""
    if tool == "Bash":
        if destructive_command(command):
            deny("Workflow guard blocked a destructive, remote, or unreviewed shell command.")
            return
        if secret_read_command(command):
            deny("Workflow guard blocked a shell read of a protected secret path.")
            return

    scope = effective_scope(project)
    state = scope.get("effective_state")
    scope_root = Path(str(scope.get("scope_root") or project)).resolve()
    candidates = path_candidates(event, cwd)

    for path in candidates:
        if is_protected(path, project):
            deny("Workflow guard blocked access to a protected path.")
            return

    if scope.get("mono_parent_readonly") and tool in {"apply_patch", "Edit", "Write"}:
        if any(not run_artifact(path, project) for path in candidates) or not candidates:
            deny("Parent orchestration is read-only until a child is active; only run artifacts may be written.")
        return

    if not state:
        return

    phase = str(state.get("phase", ""))
    if phase in {"recap", "plan", "approval", "retest", "review"} and tool in {"apply_patch", "Edit", "Write"}:
        if any(not run_artifact(path, project) for path in candidates) or not candidates:
            deny(f"The {phase} phase is read-only; only run artifacts may be written.")
        return

    if phase == "changelog" and tool in {"apply_patch", "Edit", "Write"}:
        changelog = state.get("changelog_file", "")
        expected = scope_relative(absolute_path(str(changelog), scope_root), scope_root) if changelog else None
        for path in candidates:
            if run_artifact(path, project):
                continue
            if expected is None or scope_relative(path, scope_root) != expected:
                deny("The Changelog phase may write only the current run's changelog file.")
                return
        if not candidates:
            deny("The Changelog phase requires a specific changelog file.")
        return

    if phase == "execute" and tool in {"apply_patch", "Edit", "Write"}:
        approved = {str(item).replace("\\", "/") for item in state.get("approved_files", [])}
        for path in candidates:
            relative = scope_relative(path, scope_root)
            if run_artifact(path, project):
                continue
            if relative not in approved:
                deny("This path is outside the human-approved plan. Update the plan and obtain new approval before editing it.")
                return


if __name__ == "__main__":
    main()
