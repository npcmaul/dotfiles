# Security Policy

## Scope & Hard-Deny Boundaries

This repository manages **declarative user-space dotfiles, isolated Layer 2 project environments, and red-team hardened coding-agent guards** on Omarchy Linux (`x86_64`):

- **Never Touched:** `/boot`, kernel configs, bootloader, GPU drivers, display manager, desktop environment, `/usr/share/omarchy`, `/etc/systemd`, `/etc/mise`, and root package managers (`pacman`, `sudo`).
- **Secret & Policy Protection (Fail-Closed):** `home/guards/agent_policy_guard.py` blocks secret file reads/writes (`.env*`, `~/.ssh/`, `~/.gnupg/`, `~/.aws/`, `*.pem`, `*.key`, `auth.json`, `hosts.yml`), inline interpreter secret reads (`python3 -c`, `node -e`), `ALLOW_GUARD_CHANGE` env overrides, destructive Git commands, and agent writes to `.verify-gate.json`, `.agent-env.json`, `.git/hooks/`, and managed harness hooks.
- **OS Sandbox Isolation (`home/sandbox/run-bwrap.sh`):** Enforces `--clearenv` (stripping API keys/tokens), `--unshare-net`, `--tmpfs $HOME`, workspace `.env*` `/dev/null` masking (`EACCES`), and kernel cgroup v2 `MemoryMax=4G` + `TasksMax=256`.
- **Pre-Install Skill Auditing (`home/ops/agent_env.py`):** Scans candidate Layer 2 skills for prompt-injection and `curl | sh` patterns and records SHA256 digests in `.agent-env/skill-lock.json`.

## Sandbox Threat Model

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/sandbox-threat-model-dark.svg">
  <img alt="Sandbox threat model for run-bwrap.sh" src="docs/assets/sandbox-threat-model-light.svg" width="100%">
</picture>

## Secret Scanning & Publication Gate

Every commit and CI run executes `home/guards/audit_repo_hygiene.sh` (full-history `gitleaks detect --source . -v`) plus `scripts/validate_workflow.py`.

## Reporting a Vulnerability

1. Do not open a public issue containing exploit payloads or leaked credentials.
2. Report privately via GitHub Security Advisories (`Security -> Report a vulnerability`).
3. If a credential is ever leaked in Git history, rotate/revoke it at the provider immediately before considering any history remediation.
