#!/usr/bin/env bash
set -euo pipefail

# Install the Codex Disciplined Workflow into another repository.
# Usage: ./install.sh [target] [--force] [--dry-run] [--ref <ref>]

REPO_URL="${CODEX_WORKFLOW_REPO_URL:-https://github.com/walesonn/codex-workflow}"
FORCE=0
DRY_RUN=0
REF=""
TARGET=""

while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    --force) FORCE=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    --ref) REF="${2:-}"; shift 2 ;;
    -*) echo "Unknown option: $1" >&2; exit 2 ;;
    *) if [ -z "$TARGET" ]; then TARGET="$1"; else echo "Unexpected argument: $1" >&2; exit 2; fi; shift ;;
  esac
done

TARGET="${TARGET:-$PWD}"
[ -d "$TARGET" ] || { echo "Error: target directory does not exist: $TARGET" >&2; exit 1; }
TARGET="$(cd "$TARGET" && pwd)"
SCRIPT_DIR=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

SOURCE_DIR=""
TMP_DIR=""
cleanup() { [ -z "$TMP_DIR" ] || rm -rf "$TMP_DIR"; }
trap cleanup EXIT

if [ -n "$SCRIPT_DIR" ] && [ -d "$SCRIPT_DIR/.codex/agents" ] && [ -d "$SCRIPT_DIR/.agent-workflow" ] && [ -z "$REF" ]; then
  SOURCE_DIR="$SCRIPT_DIR"
else
  TMP_DIR="$(mktemp -d)"
  if command -v git >/dev/null 2>&1; then
    git clone --quiet --depth 1 ${REF:+--branch "$REF"} "$REPO_URL" "$TMP_DIR/src"
    SOURCE_DIR="$TMP_DIR/src"
  elif command -v curl >/dev/null 2>&1; then
    URL="$REPO_URL/archive/refs/heads/${REF:-main}.tar.gz"
    curl -fsSL "$URL" | tar -xz -C "$TMP_DIR"
    SOURCE_DIR="$(find "$TMP_DIR" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
  else
    echo "Error: need git or curl to fetch the workflow." >&2
    exit 1
  fi
fi

[ -d "$SOURCE_DIR/.codex/agents" ] && [ -d "$SOURCE_DIR/.agent-workflow" ] || {
  echo "Error: source does not look like a Codex workflow: $SOURCE_DIR" >&2
  exit 1
}
[ "$TARGET" != "$SOURCE_DIR" ] || { echo "Error: target is the workflow source itself." >&2; exit 1; }

say() { printf '%s\n' "$*"; }
run() { if [ "$DRY_RUN" -eq 1 ]; then say "  [dry-run] $*"; else eval "$@"; fi; }

say "Installing Codex Disciplined Workflow"
say "  source: $SOURCE_DIR"
say "  target: $TARGET"

for sub in agents hooks skills; do
  if [ -d "$SOURCE_DIR/.codex/$sub" ]; then
    run "mkdir -p '$TARGET/.codex/$sub'"
    run "cp -R '$SOURCE_DIR/.codex/$sub/.' '$TARGET/.codex/$sub/'"
  fi
done

if [ -f "$SOURCE_DIR/.codex/hooks.json" ]; then
  if [ ! -f "$TARGET/.codex/hooks.json" ]; then
    run "mkdir -p '$TARGET/.codex'"
    run "cp '$SOURCE_DIR/.codex/hooks.json' '$TARGET/.codex/hooks.json'"
  elif [ "$FORCE" -eq 1 ] && [ "$DRY_RUN" -eq 0 ]; then
    cp "$TARGET/.codex/hooks.json" "$TARGET/.codex/hooks.json.bak"
    SOURCE="$SOURCE_DIR/.codex/hooks.json" TARGET_FILE="$TARGET/.codex/hooks.json" python3 - <<'PY'
import json, os
from pathlib import Path
src = json.loads(Path(os.environ["SOURCE"]).read_text())
dst_path = Path(os.environ["TARGET_FILE"])
dst = json.loads(dst_path.read_text())
for event, groups in src.get("hooks", {}).items():
    existing = dst.setdefault("hooks", {}).setdefault(event, [])
    for group in groups:
        if group not in existing:
            existing.append(group)
dst_path.write_text(json.dumps(dst, indent=2) + "\n")
PY
  else
    run "cp '$SOURCE_DIR/.codex/hooks.json' '$TARGET/.codex/hooks.workflow.json'"
    say "  existing hooks.json preserved; merge hooks.workflow.json manually"
  fi
fi

if [ -f "$SOURCE_DIR/.codex/config.toml" ] && [ ! -f "$TARGET/.codex/config.toml" ]; then
  run "cp '$SOURCE_DIR/.codex/config.toml' '$TARGET/.codex/config.toml'"
elif [ -f "$SOURCE_DIR/.codex/config.toml" ]; then
  run "cp '$SOURCE_DIR/.codex/config.toml' '$TARGET/.codex/config.workflow.toml'"
  say "  existing config.toml preserved; merge config.workflow.toml manually"
fi

if [ ! -d "$TARGET/.agent-workflow" ]; then
  run "cp -R '$SOURCE_DIR/.agent-workflow' '$TARGET/.agent-workflow'"
else
  ( cd "$SOURCE_DIR/.agent-workflow" && find . -type f -print0 ) | while IFS= read -r -d '' file; do
    destination="$TARGET/.agent-workflow/$file"
    if [ ! -e "$destination" ] || [ "$FORCE" -eq 1 ]; then
      run "mkdir -p '$(dirname "$destination")'"
      run "cp '$SOURCE_DIR/.agent-workflow/$file' '$destination'"
    fi
  done
fi

MARKER_BEGIN="<!-- BEGIN codex-workflow (managed by install.sh) -->"
MARKER_END="<!-- END codex-workflow (managed by install.sh) -->"
write_agents_block() {
  cat <<EOF
$MARKER_BEGIN
## Codex Disciplined Workflow

Read `.agent-workflow/instructions.md` before participating in a phase. Use
\$workflow-plan <task> to create an approval-ready plan, obtain explicit human
approval for the named run, then use \$workflow-execute <run-id>. Retest, Review,
and Changelog are mandatory after Execute. Hooks live under `.codex/` and durable
state lives under `.agent-workflow/`.
$MARKER_END
EOF
}

if [ ! -f "$TARGET/AGENTS.md" ]; then
  if [ "$DRY_RUN" -eq 1 ]; then say "  [dry-run] would create AGENTS.md"; else write_agents_block > "$TARGET/AGENTS.md"; fi
elif ! grep -qF "$MARKER_BEGIN" "$TARGET/AGENTS.md"; then
  if [ "$DRY_RUN" -eq 1 ]; then say "  [dry-run] would append workflow section to AGENTS.md"; else cp "$TARGET/AGENTS.md" "$TARGET/AGENTS.md.bak"; write_agents_block >> "$TARGET/AGENTS.md"; fi
fi

IGNORE_LINES="\n# Codex workflow runtime state\n.agent-workflow/current-run\n.agent-workflow/runs/*\n!.agent-workflow/runs/README.md\n.agent-workflow/project-profile.json"
if [ ! -f "$TARGET/.gitignore" ]; then run "printf '%b\\n' '$IGNORE_LINES' > '$TARGET/.gitignore'"; elif ! grep -qF '.agent-workflow/current-run' "$TARGET/.gitignore"; then run "printf '%b\\n' '$IGNORE_LINES' >> '$TARGET/.gitignore'"; fi

say ""
say "Installed. Open the target as a trusted Codex project, review hooks with /hooks, and run:"
say '  Use $workflow-init existing'
