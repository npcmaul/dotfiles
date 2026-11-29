#!/usr/bin/env bash
# User-space Nix and optional Docker storage hygiene helper.
# Defaults to read-only --dry-run reporting; mutates only when --apply is passed.
set -euo pipefail

APPLY=0
PRUNE_DOCKER=0
OLDER_THAN="14d"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply)
      APPLY=1
      shift
      ;;
    --docker)
      PRUNE_DOCKER=1
      shift
      ;;
    --older-than)
      [[ $# -ge 2 ]] || { echo "error: --older-than requires a duration (e.g. 14d)" >&2; exit 2; }
      OLDER_THAN="$2"
      shift 2
      ;;
    --dry-run)
      APPLY=0
      shift
      ;;
    -h|--help)
      echo "Usage: storage-hygiene.sh [--dry-run | --apply] [--older-than 14d] [--docker]"
      exit 0
      ;;
    *)
      echo "error: unknown option '$1'" >&2
      exit 2
      ;;
  esac
done

echo "=== Storage Hygiene Report (mode=$([[ "$APPLY" -eq 1 ]] && echo apply || echo dry-run)) ==="
df -h "$HOME" | awk 'NR==1 || NR==2 {print}'
if [[ -d /nix/store ]]; then
  du -sh /nix/store 2>/dev/null || true
fi
if command -v home-manager >/dev/null 2>&1; then
  gen_count="$(home-manager generations 2>/dev/null | wc -l || echo 0)"
  echo "home-manager generations: ${gen_count}"
fi

if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  docker system df
else
  echo "docker: unreachable/inactive (skipped)"
fi

if [[ "$APPLY" -eq 0 ]]; then
  echo "Dry-run complete. Re-run with --apply to collect old Nix generations (> ${OLDER_THAN})."
  exit 0
fi

if command -v nix-collect-garbage >/dev/null 2>&1; then
  nix-collect-garbage --delete-older-than "$OLDER_THAN"
fi

if [[ "$PRUNE_DOCKER" -eq 1 ]] && command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  docker system prune -f --filter "until=336h"
fi
