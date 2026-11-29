---
name: publication-gate
description: Audit Git status, diffs, full commit history, secrets, private machine data, third-party licenses, and repository visibility before staging, committing, pushing, or making a GitHub repository PUBLIC. Use before any Git commit, push, or visibility transition. Do not rewrite Git history or force-push without separate explicit approval.
compatibility: Requires git and gitleaks for full-history secret scanning.
metadata:
  author: npcmaul
  version: "2.0.0"
---

# Publication, Secret Scan, and Privacy Gate

Treat every commit, push, and visibility change as an irreversible public-disclosure event until full working tree and Git history are audited.

## Gate Checklist

1. **Automated Hygiene Check (Read-Only)**
   - Run `bash scripts/audit_repo_hygiene.sh` (from this skill directory, targeting repo root).
   - Run `git diff --check` and `python3 ~/.config/agent-workflow/guards/anti_cheat_hook.py --staged`.

2. **Scan Working Tree & Full Git History**
   - Run `gitleaks detect --source . -v` (without `--no-git`, scanning every historical commit).
   - A clean `HEAD` never makes leaked history safe.

3. **Check Non-Credential Privacy & Licensing**
   - Verify zero personal `/home/<username>` paths, private endpoints, local SQLite DBs, `.env` files, or `.greenslate-audit/` scratch directories are staged.
   - Verify third-party code/skills carry explicit open-source licenses.

4. **Stop Condition on Historical Secrets**
   - If secrets exist anywhere in history: stop immediately, keep repo `PRIVATE`, rotate credentials at provider first, and never rewrite history or force-push without explicit owner authorization.

5. **Controlled Git Execution (Only When Authorized)**
   - Review `git status` and `git diff --cached`; stage explicit paths only.
   - After push, verify remote commit SHA and visibility via `gh repo view <owner/repo> --json visibility,isPrivate,url`.

## Reference

- Security & disclosure policy: `~/Projects/github/npcmaul/dotfiles/SECURITY.md`
