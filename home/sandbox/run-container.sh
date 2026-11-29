#!/usr/bin/env bash
# Tier-2 container sandbox wrapper enforcing strict memory/CPU/PID/network ceilings
# for 15 GiB RAM hosts (--memory=4g --cpus=4 --pids-limit=256 --network=none).
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: run-container.sh [--image IMG] [--workspace DIR] [--allow-net] [--ro] [--dry-run] -- <command...>

Options:
  --image IMG      Container image (default: $AGENT_SANDBOX_IMAGE or python:3.13-slim)
  --workspace DIR  Target workspace directory to mount at /workspace (default: current directory)
  --allow-net      Permit container networking (default: --network=none)
  --ro             Mount /workspace read-only
  --dry-run        Print the resolved docker run command without executing it
  -h, --help       Show this help text
EOF
}

IMAGE="${AGENT_SANDBOX_IMAGE:-python:3.13-slim}"
WORKSPACE="$PWD"
ALLOW_NET=0
READ_ONLY=0
DRY_RUN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --image)
      [[ $# -ge 2 ]] || { echo "error: --image requires an image name" >&2; exit 2; }
      IMAGE="$2"
      shift 2
      ;;
    --workspace)
      [[ $# -ge 2 ]] || { echo "error: --workspace requires a path" >&2; exit 2; }
      WORKSPACE="$2"
      shift 2
      ;;
    --allow-net)
      ALLOW_NET=1
      shift
      ;;
    --ro)
      READ_ONLY=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    --)
      shift
      break
      ;;
    *)
      echo "error: unknown option '$1' (separate command with --)" >&2
      exit 2
      ;;
  esac
done

if [[ $# -eq 0 ]]; then
  echo "error: missing command after --" >&2
  usage >&2
  exit 2
fi

WORKSPACE="$(cd -- "$WORKSPACE" && pwd -P)"
MOUNT_MODE="rw"
[[ "$READ_ONLY" -eq 1 ]] && MOUNT_MODE="ro"

DOCKER_CMD=(
  docker run --rm
  --memory=4g
  --memory-swap=4g
  --cpus=4
  --pids-limit=256
  --cap-drop=ALL
  --security-opt=no-new-privileges
  --read-only
  --tmpfs /tmp:rw,noexec,nosuid,size=512m
  -v "${WORKSPACE}:/workspace:${MOUNT_MODE}"
  -w /workspace
)

if [[ "$ALLOW_NET" -eq 0 ]]; then
  DOCKER_CMD+=(--network=none)
fi

DOCKER_CMD+=("$IMAGE" "$@")

if [[ "$DRY_RUN" -eq 1 ]]; then
  printf '%q ' "${DOCKER_CMD[@]}"
  printf '\n'
  exit 0
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "error: docker binary not found; use run-bwrap.sh for user-space isolation" >&2
  exit 2
fi

if ! docker info >/dev/null 2>&1; then
  echo "error: docker daemon unreachable (inactive or permission denied); use run-bwrap.sh or enable rootless docker manually" >&2
  exit 2
fi

exec "${DOCKER_CMD[@]}"
