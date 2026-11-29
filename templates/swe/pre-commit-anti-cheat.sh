#!/usr/bin/env bash
# Copy to .git/hooks/pre-commit (chmod +x) inside any project repository
# to enforce deterministic anti-cheating checks before every commit.
set -euo pipefail

HOOK_SCRIPT="${HOME}/.config/agent-workflow/guards/anti_cheat_hook.py"
if [[ ! -f "$HOOK_SCRIPT" ]]; then
  echo "ANTI_CHEAT_HOOK_ERROR (fail-closed): missing $HOOK_SCRIPT" >&2
  exit 2
fi

exec python3 "$HOOK_SCRIPT" --repo "$(git rev-parse --show-toplevel)" --staged
