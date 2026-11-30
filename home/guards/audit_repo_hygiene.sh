#!/usr/bin/env bash
# Read-only repository hygiene & publication pre-flight audit.
# Usage: bash home/guards/audit_repo_hygiene.sh [repo_root]

set -euo pipefail

REPO_ROOT="${1:-$(pwd)}"
cd "$REPO_ROOT"

echo "=== Publication Hygiene Audit: $REPO_ROOT ==="

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "ERROR: Not inside a Git repository: $REPO_ROOT" >&2
  exit 2
fi

echo "[1/4] Checking unstaged and staged Git diff whitespace & conflict markers..."
git diff --check
git diff --cached --check

echo "[2/4] Checking for common sensitive or ephemeral untracked/tracked file patterns..."
SENSITIVE_MATCHES=$(git ls-files --cached --others --exclude-standard | grep -E '(^|/)\.env($|\.)|\.pem$|\.key$|\.sqlite$|\.db$|secrets/|(^|/)\.lavish/' || true)
if [[ -n "$SENSITIVE_MATCHES" ]]; then
  echo "WARNING: Potentially sensitive or ephemeral (.lavish/) filenames detected:"
  echo "$SENSITIVE_MATCHES"
  exit 1
fi
echo "OK: No sensitive or unignored .lavish/ filename patterns found in tracked or unignored files."

echo "[3/4] Checking for raw credential or private key patterns in repository files..."
if command -v rg >/dev/null 2>&1; then
  # Flag common token prefixes without printing secret values (rg uses regex by default; -e specifies pattern)
  if rg -q -n --glob '!.git' -e '(ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN (RSA|OPENSSH|EC|PGP) PRIVATE KEY-----)'; then
    echo "ERROR: Potential credential pattern matched! Run gitleaks for detailed location." >&2
    exit 1
  fi
fi
echo "OK: No raw token/private-key regex matches found."

echo "[4/4] Running gitleaks full-history scan..."
if command -v gitleaks >/dev/null 2>&1; then
  gitleaks detect --source . -v
else
  echo "INCONCLUSIVE: gitleaks not installed in PATH."
  exit 3
fi

echo "=== Limited Secret/Filename Hygiene PASSED (Manual review STILL required for personal paths, hardware notes, and non-credential privacy) ==="
