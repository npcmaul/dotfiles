# Security Policy

## Scope & Hard-Deny Boundaries

This repository manages **declarative user-space dotfiles and deterministic coding-agent guards** on Omarchy Linux (`x86_64`). By design:

- **Never Touched:** `/boot`, kernel configs, bootloader, GPU drivers, display manager, desktop environment, `/usr/share/omarchy`, `/etc/systemd`, `/etc/mise`, and root package managers (`pacman`, `sudo`).
- **Secret Stores Blocked (Fail-Closed):** `.env` (except `.env.example`/`.template`), `~/.ssh/`, `~/.gnupg/`, `~/.aws/`, `*.pem`, `*.key`, `~/.config/gh/hosts.yml`, `~/.codex/auth.json`, `~/.copilot/config.json`.
- **Fail-Closed Guards:** `home/guards/agent_policy_guard.py` blocks malformed/empty hook payloads, destructive Git operations (`git push --force`, `git reset --hard`, `git clean -f`), and OS-managed path writes.
- **Sandbox Isolation:** `home/sandbox/run-bwrap.sh` shadows `$HOME` with ephemeral `tmpfs`, masks workspace `.env` with `/dev/null`, disables network access (`--unshare-net`), and enforces kernel cgroup v2 `MemoryMax=4G` + `TasksMax=256`.

## Secret Scanning & Publication Gate

Every commit and CI run executes `skills/publication-gate/scripts/audit_repo_hygiene.sh` with full-history `gitleaks detect --source . -v` plus static checks in `scripts/validate_workflow.py` rejecting personal `/home/<username>` paths and credential regex patterns.

## Reporting a Vulnerability

If you discover a guard bypass, sandbox escape, or accidental secret exposure:

1. **Do not** open a public issue containing exploit payloads or leaked credentials.
2. Report privately via GitHub Security Advisories (`Security -> Report a vulnerability`) or contact the repository owner directly.
3. Include the exact guard/script path, minimal triggering input, expected fail-closed outcome, and observed behavior.
4. If a credential is ever leaked in Git history, **rotate/revoke the secret at the provider immediately** before considering any repository history remediation.
