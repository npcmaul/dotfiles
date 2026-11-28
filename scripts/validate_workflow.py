#!/usr/bin/env python3
"""Deterministic structural and consistency validator for the dotfiles workflow system.

Notice: Passing this validator certifies structural syntax, cross-references,
progressive-disclosure limits, and text hygiene only. It does NOT certify semantic
correctness or runtime behavioral reliability of AI agents.
"""

from __future__ import annotations

import pathlib
import re
import sys


REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
MAX_GLOBAL_AGENTS_LINES = 120
MAX_SKILL_LINES = 500
MAX_SKILL_NAME_LEN = 64
MAX_SKILL_DESC_LEN = 1024

EXPECTED_SKILLS = {
    "intent-and-contract",
    "repo-plan-and-execute",
    "checkpoint-and-handoff",
    "evidence-verification",
    "independent-review",
    "publication-gate",
}

REQUIRED_DOC_METADATA = (
    "Purpose:",
    "Scope:",
    "Status:",
    "Version:",
    "Source / Provenance:",
    "Related Documents:",
    "Maintenance:",
)


def check_global_agents(errors: list[str]) -> None:
    agents_path = REPO_ROOT / "home" / "AGENTS.md"
    if not agents_path.is_file():
        errors.append("Missing canonical home/AGENTS.md")
        return
    lines = agents_path.read_text(encoding="utf-8").splitlines()
    if len(lines) > MAX_GLOBAL_AGENTS_LINES:
        errors.append(
            f"home/AGENTS.md exceeds progressive-disclosure limit: {len(lines)} > {MAX_GLOBAL_AGENTS_LINES} lines"
        )


def check_skills(errors: list[str]) -> list[pathlib.Path]:
    skills_dir = REPO_ROOT / "skills"
    if not skills_dir.is_dir():
        errors.append("Missing skills/ directory")
        return []

    found_dirs = {p.name for p in skills_dir.iterdir() if p.is_dir()}
    missing = EXPECTED_SKILLS - found_dirs
    extra = found_dirs - EXPECTED_SKILLS
    if missing:
        errors.append(f"Missing expected skill directories: {sorted(missing)}")
    if extra:
        errors.append(f"Unexpected skill directories not registered in EXPECTED_SKILLS: {sorted(extra)}")

    skill_files: list[pathlib.Path] = []
    name_re = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

    home_nix = (REPO_ROOT / "home.nix").read_text(encoding="utf-8")
    for sk_dir_name in sorted(EXPECTED_SKILLS):
        sk_dir = skills_dir / sk_dir_name
        if not sk_dir.is_dir():
            continue
        sk_manifest = sk_dir / "SKILL.md"
        if not sk_manifest.is_file():
            errors.append(f"Missing required SKILL.md manifest in skills/{sk_dir_name}/")
            continue
        skill_files.append(sk_manifest)
        expected_nix_ref = f"./skills/{sk_dir_name}"
        if expected_nix_ref not in home_nix:
            errors.append(f"home.nix does not expose skill symlink source: {expected_nix_ref}")

    for sk in skill_files:
        text = sk.read_text(encoding="utf-8")
        lines = text.splitlines()
        if len(lines) >= MAX_SKILL_LINES:
            errors.append(f"SKILL.md exceeds {MAX_SKILL_LINES} lines ({len(lines)}): {sk.relative_to(REPO_ROOT)}")

        fm_match = re.match(r"^---\n(.*?)\n---", text, flags=re.S)
        if not fm_match:
            errors.append(f"Missing YAML frontmatter in {sk.relative_to(REPO_ROOT)}")
            continue

        fm = fm_match.group(1)
        name_m = re.search(r"^name:\s*(.+)$", fm, flags=re.M)
        desc_m = re.search(r"^description:\s*(.+)$", fm, flags=re.M)

        if not name_m:
            errors.append(f"Missing `name` in frontmatter: {sk.relative_to(REPO_ROOT)}")
        else:
            name = name_m.group(1).strip().strip("'\"")
            if len(name) > MAX_SKILL_NAME_LEN or not name_re.match(name) or name != sk.parent.name:
                errors.append(
                    f"Invalid skill `name` `{name}` in {sk.relative_to(REPO_ROOT)} (must match `{sk.parent.name}`)"
                )

        if not desc_m:
            errors.append(f"Missing `description` in frontmatter: {sk.relative_to(REPO_ROOT)}")
        else:
            desc = desc_m.group(1).strip().strip("'\"")
            if not desc or len(desc) > MAX_SKILL_DESC_LEN:
                errors.append(
                    f"Invalid `description` length ({len(desc)}) in {sk.relative_to(REPO_ROOT)}"
                )

    return skill_files


def check_markdown_docs(errors: list[str]) -> list[pathlib.Path]:
    md_files = sorted(
        list(REPO_ROOT.glob("*.md"))
        + list(REPO_ROOT.glob("home/*.md"))
        + list(REPO_ROOT.glob("docs/**/*.md"))
        + list(REPO_ROOT.glob("skills/**/*.md"))
    )

    link_re = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#([^)]+))?\)")
    for md in md_files:
        rel = md.relative_to(REPO_ROOT)
        text = md.read_text(encoding="utf-8")

        # Required metadata on non-template docs under docs/
        if rel.parts[0] == "docs" and "templates" not in rel.parts:
            for key in REQUIRED_DOC_METADATA:
                if key not in text:
                    errors.append(f"Missing metadata `{key}` in {rel}")

        # Relative link & anchor checks outside fenced code blocks
        stripped = re.sub(r"```.*?```", "", text, flags=re.S)
        for m in link_re.finditer(stripped):
            target_raw, frag = m.group(1).strip(), m.group(2)
            if target_raw.startswith(("http://", "https://", "mailto:", "~/")):
                continue
            target = (md.parent / target_raw).resolve()
            if not target.is_relative_to(REPO_ROOT):
                errors.append(f"Link escapes repository root in {rel}: -> {target_raw}")
            elif not target.exists():
                errors.append(f"Broken link in {rel}: -> {target_raw}")
            elif frag and target.is_file() and target.suffix.lower() == ".md":
                target_body = target.read_text(encoding="utf-8")
                anchors = {
                    re.sub(r"[^a-z0-9 -]", "", h.lower()).strip().replace(" ", "-")
                    for h in re.findall(r"^#+\s+(.+)$", target_body, flags=re.M)
                }
                if frag.lower() not in anchors:
                    errors.append(f"Broken heading anchor in {rel}: -> {target_raw}#{frag}")

    return md_files


def check_consistency_and_privacy(md_files: list[pathlib.Path], errors: list[str]) -> None:
    deprecated_tier_re = re.compile(r"\bRisk (?:Tier|Level|Classification).*?\b(?:LOW|MEDIUM|HIGH|CRITICAL)\b")
    for md in md_files:
        rel = str(md.relative_to(REPO_ROOT))
        text = md.read_text(encoding="utf-8")
        if rel.startswith(("docs/templates/", "skills/")):
            if deprecated_tier_re.search(text):
                errors.append(f"Deprecated risk label (use GREEN/YELLOW/RED) found in {rel}")

        # Guard against accidentally committing absolute /home/<username> paths
        abs_home = re.findall(r"(?<![.\w])/home/(?!user\b|\$\{|<)[A-Za-z0-9._-]+", text)
        if abs_home:
            errors.append(f"Potential personal absolute /home path in {rel}: {abs_home}")


def main() -> int:
    errors: list[str] = []
    check_global_agents(errors)
    skills = check_skills(errors)
    md_files = check_markdown_docs(errors)
    check_consistency_and_privacy(md_files, errors)

    print(f"Validated {len(md_files)} markdown files and {len(skills)} skills.")
    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1

    print("PASS: All structural, link, SKILL.md, metadata, and consistency checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
