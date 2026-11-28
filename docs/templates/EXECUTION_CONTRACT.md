# Execution Contract

- **Contract ID / Task ID:**
- **Task Class:** `scout` (read-only, `write_paths` empty) | `ship` (bounded write)
- **Risk Tier:** `LOW` | `MEDIUM` | `HIGH` | `CRITICAL`
- **Human Authorization Reference:**

## 1. Target & Baseline
- **Repository Root:**
- **Worktree Path:**
- **Expected Branch & Starting HEAD:**

## 2. Path Boundaries
- **Read Paths:**
- **Write Paths (Owned exclusively by this task):**
- **Forbidden Paths:** (Sibling repos, `/usr/share/omarchy`, `/etc/mise`, credentials, unrelated dirty worktrees)

## 3. Inputs & Dependencies
-

## 4. Acceptance Criteria & Verification Commands
1.
- **Verification commands:**
  - `git status`
  - `git diff --check`

## 5. Budgets & Stop Conditions
- **Retry Budget:** 1 initial attempt + max 2 retries (3 total)
- **Fail-Closed Stop Conditions:**
  - Unexpected dirty state in owned files
  - Verification command blocked (report `INCONCLUSIVE`, never fabricate `PASS`)
  - Discovery of secrets or unapproved destructive requirements
