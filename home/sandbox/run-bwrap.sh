#!/usr/bin/env bash
# Tier-1 low-RAM OS namespace + user cgroup v2 sandbox using bubblewrap + systemd-run.
# Enforces:
#   - MemoryMax=4G & TasksMax=256 (user systemd cgroup v2 when bus is active)
#   - --clearenv environment sanitization (strips API keys, tokens, ALLOW_GUARD_CHANGE)
#   - --unshare-net default (offline by default), --unshare-pid, --unshare-ipc, --unshare-uts
#   - Ephemeral --tmpfs $HOME (hides ~/.ssh, ~/.gnupg, ~/.aws, ~/.config/gh, auth tokens)
#   - Workspace .env & .env.* (except .env.example/.template) masked via /dev/null (EACCES)
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: run-bwrap.sh [--workspace DIR] [--mem-max 4G] [--tasks-max 256] [--allow-net] [--ro] [--no-cgroup] [--dry-run] -- <command...>

Options:
  --workspace DIR  Target workspace directory to expose (default: current directory)
  --mem-max SIZE   systemd user cgroup MemoryMax cap (default: 4G)
  --tasks-max N    systemd user cgroup TasksMax cap (default: 256)
  --allow-net      Permit network access (default: --unshare-net)
  --ro             Mount workspace read-only instead of read-write
  --no-cgroup      Skip systemd-run --user --scope wrapper (pure bwrap only)
  --dry-run        Print the resolved command without executing it
  -h, --help       Show this help text
EOF
}

WORKSPACE="$PWD"
MEM_MAX="4G"
TASKS_MAX="256"
ALLOW_NET=0
READ_ONLY=0
USE_CGROUP=1
DRY_RUN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --workspace)
      [[ $# -ge 2 ]] || { echo "error: --workspace requires a path" >&2; exit 2; }
      WORKSPACE="$2"
      shift 2
      ;;
    --mem-max)
      [[ $# -ge 2 ]] || { echo "error: --mem-max requires a size (e.g. 4G)" >&2; exit 2; }
      MEM_MAX="$2"
      shift 2
      ;;
    --tasks-max)
      [[ $# -ge 2 ]] || { echo "error: --tasks-max requires an integer" >&2; exit 2; }
      TASKS_MAX="$2"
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
    --no-cgroup)
      USE_CGROUP=0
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

# Build sanitized PATH containing standard system bins + user nix profile (read-only) if present.
SAFE_PATH="/usr/local/bin:/usr/bin:/bin"
if [[ -d "${HOST_HOME}/.nix-profile/bin" ]]; then
  SAFE_PATH="${HOST_HOME}/.nix-profile/bin:${SAFE_PATH}"
fi

BWRAP_CMD=(bwrap --die-with-parent --new-session --clearenv --unshare-pid --unshare-ipc --unshare-uts)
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
# Expose ~/.nix-profile read-only if present so sandboxed Python/pytest/ruff/duckdb work offline.
if [[ -e "${HOST_HOME}/.nix-profile" ]]; then
  NIX_PROF_REAL="$(readlink -f "${HOST_HOME}/.nix-profile")"
  BWRAP_CMD+=(--symlink "$NIX_PROF_REAL" "${HOST_HOME}/.nix-profile")
fi

# Expose only the explicitly scoped workspace.
if [[ "$READ_ONLY" -eq 1 ]]; then
  BWRAP_CMD+=(--ro-bind "$WORKSPACE" "$WORKSPACE")
else
  BWRAP_CMD+=(--bind "$WORKSPACE" "$WORKSPACE")
fi

# If workspace is a git worktree (regular .git file pointing outside WORKSPACE,
# e.g. `git worktree add` or `no-mistakes` disposable worktrees), expose its
# resolved gitdir / common git dir read-only so `git diff --check` works offline.
if [[ -f "${WORKSPACE}/.git" ]] && command -v git >/dev/null 2>&1; then
  WT_GIT_COMMON="$(git -C "$WORKSPACE" rev-parse --path-format=absolute --git-common-dir 2>/dev/null || true)"
  WT_GIT_DIR="$(git -C "$WORKSPACE" rev-parse --path-format=absolute --git-dir 2>/dev/null || true)"
  if [[ -n "$WT_GIT_COMMON" && -d "$WT_GIT_COMMON" && "$WT_GIT_COMMON" != "$WORKSPACE" && "$WT_GIT_COMMON" != "$WORKSPACE/"* ]]; then
    BWRAP_CMD+=(--ro-bind "$WT_GIT_COMMON" "$WT_GIT_COMMON")
  fi
  if [[ -n "$WT_GIT_DIR" && -d "$WT_GIT_DIR" && "$WT_GIT_DIR" != "$WT_GIT_COMMON" && "$WT_GIT_DIR" != "$WT_GIT_COMMON/"* && "$WT_GIT_DIR" != "$WORKSPACE" && "$WT_GIT_DIR" != "$WORKSPACE/"* ]]; then
    BWRAP_CMD+=(--ro-bind "$WT_GIT_DIR" "$WT_GIT_DIR")
  fi
fi

# Mask .env and .env.* secret files inside workspace (except .env.example / .env.template).
while IFS= read -r -d '' envf; do
  base="$(basename "$envf")"
  case "$base" in
    .env.example|.env.template|.env.sample) ;;
    *) BWRAP_CMD+=(--ro-bind /dev/null "$envf") ;;
  esac
done < <(find "$WORKSPACE" -maxdepth 3 -type f \( -name '.env' -o -name '.env.*' \) -print0 2>/dev/null || true)

BWRAP_CMD+=(
  --chdir "$WORKSPACE"
  --setenv HOME "$HOST_HOME"
  --setenv PATH "$SAFE_PATH"
  --setenv TMPDIR "/tmp"
  --setenv LANG "${LANG:-C.UTF-8}"
  --setenv TERM "${TERM:-xterm-256color}"
  --setenv AGENT_SANDBOXED "1"
  --
  "$@"
)

FINAL_CMD=("${BWRAP_CMD[@]}")
if [[ "$USE_CGROUP" -eq 1 ]] && command -v systemd-run >/dev/null 2>&1; then
  if [[ "$DRY_RUN" -eq 1 ]] || systemctl --user is-system-running >/dev/null 2>&1 || [[ -S "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/bus" ]]; then
    FINAL_CMD=(
      systemd-run --user --scope --quiet
      -p "MemoryMax=${MEM_MAX}"
      -p "TasksMax=${TASKS_MAX}"
      --
      "${BWRAP_CMD[@]}"
    )
  fi
fi

if [[ "$DRY_RUN" -eq 1 ]]; then
  printf '%q ' "${FINAL_CMD[@]}"
  printf '\n'
  exit 0
fi

if ! command -v bwrap >/dev/null 2>&1; then
  echo "error: bwrap binary not found on host; install bubblewrap manually or use run-container.sh" >&2
  exit 2
fi

exec "${FINAL_CMD[@]}"
