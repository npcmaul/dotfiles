---
name: swe-e2e-quality
description: Enforce end-to-end user-flow bug reproduction and high UI visual polish standards in swe projects. Use when reproducing or fixing software bugs, or when running end-to-end UI verification.
license: MIT
---

# SWE End-to-End Quality & UI Polish

Apply these domain standards across all `swe` repositories.

## 1. End-to-End Bug Reproduction First

When fixing a bug, start by reproducing it in an end-to-end setting as closely aligned as possible with how an end user experiences it.
Confirm the reproduced failure matches the reported symptoms before writing a fix.
Re-run the same end-to-end reproduction after implementing the fix to verify the real problem is solved.

## 2. UI Visual Polish Discipline

When end-to-end testing a product UI, inspect visual alignment, spacing, typography, states, and layout details carefully.
Fix visual defects that are directly related to the feature or surface under test right away.
If you spot an unrelated visual glitch outside the current task scope, record it clearly as a follow-up item instead of silently mixing unrelated edits into the active diff.
