"""Shared, fail-safe helpers for the Codex workflow hooks."""

from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any


def project_dir_for(cwd: str | None) -> Path:
    """Find the nearest project containing workflow state, or use cwd."""
    start = Path(cwd or os.getcwd()).resolve()
    candidates = [start, *start.parents]
    for candidate in candidates:
        if (candidate / ".agent-workflow").is_dir():
            return candidate
    return start


def load_json(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else None
    except (OSError, ValueError, TypeError):
        return None


def load_state(project_dir: Path) -> tuple[dict[str, Any] | None, Path | None]:
    current = project_dir / ".agent-workflow" / "current-run"
    try:
        run_id = current.read_text(encoding="utf-8").strip()
    except OSError:
        return None, None
    if not run_id or "/" in run_id or "\\" in run_id or ".." in run_id:
        return None, None
    state_path = project_dir / ".agent-workflow" / "runs" / run_id / "state.json"
    return load_json(state_path), state_path


def safe_relative(value: str) -> bool:
    path = Path(value)
    return not path.is_absolute() and ".." not in path.parts


def resolve_scope(project_dir: Path, repository_root: str | None) -> Path | None:
    root = repository_root or "."
    if not safe_relative(root):
        return None
    scope = (project_dir / root).resolve()
    try:
        if os.path.commonpath((str(project_dir), str(scope))) != str(project_dir):
            return None
    except ValueError:
        return None
    return scope


def effective_scope(project_dir: Path) -> dict[str, Any]:
    """Resolve standalone or active-child monorepo enforcement scope."""
    state, state_path = load_state(project_dir)
    result: dict[str, Any] = {
        "effective_state": None,
        "scope_root": str(project_dir),
        "mono_parent_readonly": False,
        "child_run_dir": None,
        "run_dir": None,
    }
    if not state or not state_path:
        return result
    run_dir = state_path.parent
    result["run_dir"] = str(run_dir)
    if state.get("mono") is True:
        active = state.get("active_child")
        if not active:
            result["mono_parent_readonly"] = True
            return result
        child = next((item for item in state.get("children", []) if item.get("name") == active), None)
        child_file = (child or {}).get("state_file")
        if not child or not isinstance(child_file, str) or not safe_relative(child_file):
            result["mono_parent_readonly"] = True
            return result
        child_path = project_dir / child_file
        child_state = load_json(child_path)
        scope = resolve_scope(project_dir, (child_state or {}).get("repository_root", "."))
        if not child_state or scope is None:
            result["mono_parent_readonly"] = True
            return result
        result.update({
            "effective_state": child_state,
            "scope_root": str(scope),
            "child_run_dir": str(child_path.parent),
        })
        return result
    scope = resolve_scope(project_dir, state.get("repository_root", "."))
    result["effective_state"] = state
    result["scope_root"] = str(scope or project_dir)
    return result


def event_tool_name(event: dict[str, Any]) -> str:
    return str(event.get("tool_name") or event.get("tool") or event.get("name") or "")


def event_input(event: dict[str, Any]) -> dict[str, Any]:
    value = event.get("tool_input")
    if isinstance(value, dict):
        return value
    value = event.get("arguments")
    if isinstance(value, dict):
        return value
    value = event.get("input")
    return value if isinstance(value, dict) else {}


def absolute_path(raw: str, cwd: Path) -> Path:
    value = Path(raw)
    return value.resolve() if value.is_absolute() else (cwd / value).resolve()


def path_candidates(event: dict[str, Any], cwd: Path) -> list[Path]:
    args = event_input(event)
    values: list[str] = []
    for key in ("file_path", "path", "filename", "target_file"):
        value = args.get(key)
        if isinstance(value, str) and value:
            values.append(value)
    tool = event_tool_name(event)
    if tool in {"apply_patch", "Edit", "Write"}:
        patch = args.get("patch") or args.get("input") or args.get("content") or ""
        if isinstance(patch, str):
            for match in re.finditer(r"^\*\*\* (?:Update|Add|Delete|Move to) File: (.+)$", patch, re.MULTILINE):
                values.append(match.group(1).strip())
    return [absolute_path(value, cwd) for value in values]


def run_artifact(path: Path, project_dir: Path) -> bool:
    try:
        relative = path.resolve().relative_to(project_dir.resolve())
    except ValueError:
        return False
    parts = relative.parts
    return any(parts[index:index + 2] == (".agent-workflow", "runs") for index in range(max(0, len(parts) - 1)))


def scope_relative(path: Path, scope_root: Path) -> str | None:
    try:
        return path.resolve().relative_to(scope_root.resolve()).as_posix()
    except ValueError:
        return None


def protected_patterns(project_dir: Path) -> list[str]:
    config = project_dir / ".agent-workflow" / "config.yml"
    patterns: list[str] = []
    try:
        lines = config.read_text(encoding="utf-8").splitlines()
    except OSError:
        return patterns
    in_section = False
    for line in lines:
        stripped = line.strip()
        if stripped == "protected_paths:":
            in_section = True
            continue
        if in_section and stripped and not line.startswith("  "):
            break
        if in_section and stripped.startswith("-"):
            patterns.append(stripped[1:].strip().strip('"\''))
    return patterns


def is_protected(path: Path, project_dir: Path) -> bool:
    relative = scope_relative(path, project_dir)
    if relative is None:
        return False
    return any(fnmatch.fnmatch(relative, pattern) or fnmatch.fnmatch(relative, pattern.lstrip("./")) for pattern in protected_patterns(project_dir))


def git_read_only_command(command: str) -> bool:
    return bool(re.search(r"(^|[;&|\s])git\s+(status|diff|log|show|rev-parse|ls-files|branch\s+--show-current)(\s|$)", command))


def destructive_command(command: str) -> bool:
    patterns = [
        r"(^|[;&|\s])git\s+(push|reset|clean|checkout|restore|commit|rebase|merge)(\s|$)",
        r"(^|[;&|\s])rm\s+-rf(\s|$)",
        r"(^|[;&|\s])sudo(\s|$)",
        r"(curl|wget)[^\n]*\|\s*(sh|bash)(\s|$)",
    ]
    return any(re.search(pattern, command) for pattern in patterns)


def secret_read_command(command: str) -> bool:
    return bool(re.search(r"(?:cat|head|tail|less|more|sed|awk|grep|rg)[^\n]*(?:^|[ /])(?:\.env(?:\.[^ /]+)?|secrets/)", command, re.IGNORECASE))


def deny(reason: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        },
        "systemMessage": reason,
    }))


def read_event() -> dict[str, Any]:
    try:
        value = json.load(os.fdopen(0, encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}
