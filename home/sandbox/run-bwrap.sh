#!/usr/bin/env bash
# Tier-1 low-RAM OS namespace sandbox using bubblewrap (user-space only).
# Isolates workspace writes, masks $HOME secrets via tmpfs, and disables network by default.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: run-bwrap.sh [--workspace DIR] [--allow-net] [--ro] [--dry-run] -- <command...>

Options:
  --workspace DIR  Target workspace directory to expose (default: current directory)
  --allow-net      Permit network access (default: --unshare-net)
  --ro             Mount workspace read-only instead of read-write
  --dry-run        Print the resolved bwrap command without executing it
  -h, --help       Show this help text
EOF
}

WORKSPACE="$PWD"
ALLOW_NET=0
READ_ONLY=0
DRY_RUN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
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
HOST_HOME="${HOME:?HOME must be set}"

if [[ "$WORKSPACE" == "$HOST_HOME" ]]; then
  echo "error: refusing to bind entire HOME directory as writable workspace; pass a project subdir" >&2
  exit 2
fi

BWRAP_CMD=(bwrap --die-with-parent --new-session --unshare-pid --unshare-ipc --unshare-uts)
if [[ "$ALLOW_NET" -eq 0 ]]; then
  BWRAP_CMD+=(--unshare-net)
fi

BWRAP_CMD+=(--proc /proc --dev /dev --tmpfs /tmp --tmpfs /run)

# Mount OS read-only trees while preserving Arch/Omarchy merged-/usr symlinks.
for p in /usr /etc; do
  [[ -d "$p" ]] && BWRAP_CMD+=(--ro-bind "$p" "$p")
done
for p in /bin /sbin /lib /lib64; do
  if [[ -L "$p" ]]; then
    BWRAP_CMD+=(--symlink "$(readlink "$p")" "$p")
  elif [[ -d "$p" ]]; then
    BWRAP_CMD+=(--ro-bind "$p" "$p")
  fi
done
[[ -d /nix ]] && BWRAP_CMD+=(--ro-bind /nix /nix)

# Mask host $HOME (hides ~/.ssh, ~/.gnupg, ~/.aws, ~/.config/gh, auth tokens) with ephemeral tmpfs.
BWRAP_CMD+=(--tmpfs "$HOST_HOME")

# Expose only the explicitly scoped workspace.
if [[ "$READ_ONLY" -eq 1 ]]; then
  BWRAP_CMD+=(--ro-bind "$WORKSPACE" "$WORKSPACE")
else
  BWRAP_CMD+=(--bind "$WORKSPACE" "$WORKSPACE")
fi

BWRAP_CMD+=(
  --chdir "$WORKSPACE"
  --setenv HOME "$HOST_HOME"
  --setenv PATH "/usr/local/bin:/usr/bin:/bin"
  --setenv TMPDIR "/tmp"
  --
  "$@"
)

if [[ "$DRY_RUN" -eq 1 ]]; then
  printf '%q ' "${BWRAP_CMD[@]}"
  printf '\n'
  exit 0
fi

if ! command -v bwrap >/dev/null 2>&1; then
  echo "error: bwrap binary not found on host; install bubblewrap manually or use run-container.sh" >&2
  exit 2
fi

exec "${BWRAP_CMD[@]}"
