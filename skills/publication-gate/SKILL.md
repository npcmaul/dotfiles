---
name: publication-gate
description: Audit Git status, diffs, full commit history, secrets, private machine data, third-party licenses, and repository visibility before staging, committing, pushing, or making a GitHub repository PUBLIC. Use before any Git commit, push, or visibility transition. Do not rewrite Git history or force-push without separate explicit approval.
compatibility: Requires git; optionally uses gitleaks and gh CLI if installed and authenticated.
metadata:
  author: npcmaul
  version: "1.0.0"
---

# Git and Public Visibility Security Gate

Prevent accidental exposure of credentials, tokens, private host data, or unattributed third-party files in commits, pushes, and `PRIVATE` -> `PUBLIC` GitHub transitions.

## Gate Checklist

1. **Run Automated Hygiene Check (Read-Only)**
   - Run `bash scripts/audit_repo_hygiene.sh` (from this skill directory, targeting the repo root) or execute the steps manually below.
   - Run `git diff --check` to verify clean whitespace and zero conflict markers.

2. **Scan Working Tree AND Full Git History**
   - Run `gitleaks detect --source . -v` (WITHOUT `--no-git`, so **all historical commits** are scanned).
   - Inspect `git log -p` on private repos before publishing; a clean `HEAD` does **not** make history safe.

3. **Check Non-Credential Privacy & Attribution**
   - Inspect tracked/staged files for private API endpoints, internal hostnames, absolute personal paths outside standard dotfiles conventions, local DBs, or unignored `.env` files.
   - Verify derived graph/generated artifacts (`graphify-out/`, `graph.json`, `graph.html`, `memory/`, `reflections/LESSONS.md`, `.graphify_learning.json`, or query-log paths) are excluded via `.gitignore` / `.git/info/exclude` and not staged unintentionally.
   - Verify third-party skills/code carry explicit open-source licenses and attribution.

4. **Stop Condition on Historical Secrets**
   - If secrets exist anywhere in Git history:
     - **STOP** immediately; keep repository `PRIVATE`.
     - **Never** assume deleting a file in a new commit removes exposure.
     - **Never** rewrite history or `git push --force` without explicit owner authorization after rotating leaked credentials at the provider first.

5. **Controlled Git Execution (Only When Authorized)**
   - Review `git status` and full staged diff (`git diff --cached`).
   - Stage only explicit intended paths (`git add <paths>`); never blindly stage local state.
   - After push or visibility change, verify remote commit SHA and actual visibility via `gh repo view <owner/repo> --json visibility,isPrivate,url`.

## Reference

- Authority & publication security rules: `~/Projects/github/npcmaul/dotfiles/docs/workflow/04-AUTHORITY-AND-SECURITY.md`
