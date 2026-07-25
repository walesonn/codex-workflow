#!/usr/bin/env python3
"""Record Codex tool events in the active workflow run."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from workflow_common import effective_scope, project_dir_for, read_event


SENSITIVE = {"password", "token", "secret", "api_key", "authorization", "credential"}


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: "[REDACTED]" if any(term in key.lower() for term in SENSITIVE) else redact(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def append(path: Path, event: dict[str, Any], child: str | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    record: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "event": redact(event),
    }
    if child:
        record["child"] = child
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, separators=(",", ":")) + "\n")


def main() -> None:
    event = read_event()
    project = project_dir_for(str(event.get("cwd") or os.getcwd()))
    state, state_path = (None, None)
    current = project / ".agent-workflow" / "current-run"
    try:
        run_id = current.read_text(encoding="utf-8").strip()
        state_path = project / ".agent-workflow" / "runs" / run_id / "state.json"
        state = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return
    if not run_id or not isinstance(state, dict):
        return
    parent_dir = state_path.parent
    scope = effective_scope(project)
    child_dir = scope.get("child_run_dir")
    if child_dir:
        child_path = Path(str(child_dir))
        append(child_path / "tool-events.jsonl", event)
        child_name = child_path.parent.parent.parent.name if len(child_path.parents) >= 3 else None
        append(parent_dir / "tool-events.jsonl", event, child_name)
    else:
        append(parent_dir / "tool-events.jsonl", event)


if __name__ == "__main__":
    main()
