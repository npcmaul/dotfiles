#!/usr/bin/env python3
"""Deterministic clean-slate structural, wiring, link, anti-hobbling, and privacy validator."""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
MAX_GLOBAL_AGENTS_LINES = 60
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

EXPECTED_HOME_EXPOSURES = (
    "./home/AGENTS.md",
    "./home/guards/agent_policy_guard.py",
    "./home/guards/policy-check.sh",
    "./home/guards/verify_gate.py",
    "./home/guards/retry_breaker.py",
    "./home/guards/anti_cheat_hook.py",
    "./home/sandbox/run-bwrap.sh",
    "./home/sandbox/run-container.sh",
    "./home/sandbox/storage-hygiene.sh",
    "./home/ops/agent_ops_db.py",
    "./home/harnesses/antigravity/hooks.json",
    "./home/harnesses/codex/rules",
    "./home/harnesses/codex/hooks.json",
)

REQUIRED_ROOT_DOCS = (
    "README.md",
    "ARCHITECTURE.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CHANGELOG.md",
    "LICENSE",
    ".verify-gate.json",
)

HOBBLING_RE = re.compile(r"\b(?:NEVER|IMPORTANT|CRITICAL|MUST)!")
DYNAMIC_PREFIX_RE = re.compile(r"\b20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}")


def check_global_agents(errors: list[str], repo_root: pathlib.Path = REPO_ROOT) -> int:
    agents_path = repo_root / "home" / "AGENTS.md"
    if not agents_path.is_file():
        errors.append("Missing canonical home/AGENTS.md")
        return 0
    text = agents_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if len(lines) > MAX_GLOBAL_AGENTS_LINES:
        errors.append(
            f"home/AGENTS.md exceeds strict clean-slate cap: {len(lines)} > {MAX_GLOBAL_AGENTS_LINES} lines"
        )
    if DYNAMIC_PREFIX_RE.search(text):
        errors.append("home/AGENTS.md contains dynamic timestamp (breaks append-only prompt caching)")
    if HOBBLING_RE.search(text):
        errors.append("home/AGENTS.md contains ALL-CAPS hobbling directive (!)")
    return len(lines)


def check_skills(errors: list[str], repo_root: pathlib.Path = REPO_ROOT) -> list[pathlib.Path]:
    skills_dir = repo_root / "skills"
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
    home_nix = (repo_root / "home.nix").read_text(encoding="utf-8")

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
            errors.append(f"SKILL.md exceeds {MAX_SKILL_LINES} lines ({len(lines)}): {sk.relative_to(repo_root)}")
        if HOBBLING_RE.search(text):
            errors.append(f"Hobbling ALL-CAPS directive (!) found in {sk.relative_to(repo_root)}")

        fm_match = re.match(r"^---\n(.*?)\n---", text, flags=re.S)
        if not fm_match:
            errors.append(f"Missing YAML frontmatter in {sk.relative_to(repo_root)}")
            continue
        fm = fm_match.group(1)
        name_m = re.search(r"^name:\s*(.+)$", fm, flags=re.M)
        desc_m = re.search(r"^description:\s*(.+)$", fm, flags=re.M)
        if not name_m:
            errors.append(f"Missing `name` in frontmatter: {sk.relative_to(repo_root)}")
        else:
            name = name_m.group(1).strip().strip("'\"")
            if len(name) > MAX_SKILL_NAME_LEN or not name_re.match(name) or name != sk.parent.name:
                errors.append(f"Invalid skill `name` `{name}` in {sk.relative_to(repo_root)}")
        if not desc_m:
            errors.append(f"Missing `description` in frontmatter: {sk.relative_to(repo_root)}")
        else:
            desc = desc_m.group(1).strip().strip("'\"")
            if not desc or len(desc) > MAX_SKILL_DESC_LEN:
                errors.append(f"Invalid `description` length ({len(desc)}) in {sk.relative_to(repo_root)}")

    return skill_files


def check_live_hook_wiring(errors: list[str], repo_root: pathlib.Path = REPO_ROOT) -> None:
    """Ensure guards and verification gates are actively wired, never passive scripts."""
    agy_hooks_path = repo_root / "home" / "harnesses" / "antigravity" / "hooks.json"
    if agy_hooks_path.is_file():
        agy_text = agy_hooks_path.read_text(encoding="utf-8")
        if "policy-check.sh --harness agy" not in agy_text:
            errors.append("antigravity/hooks.json missing PreToolUse policy-check.sh wiring")
        if "verify_gate.py --harness agy-stop" not in agy_text:
            errors.append("antigravity/hooks.json missing Stop verify_gate.py wiring")
    else:
        errors.append("Missing home/harnesses/antigravity/hooks.json")

    codex_hooks_path = repo_root / "home" / "harnesses" / "codex" / "hooks.json"
    if codex_hooks_path.is_file():
        codex_text = codex_hooks_path.read_text(encoding="utf-8")
        if "policy-check.sh --harness codex" not in codex_text:
            errors.append("codex/hooks.json missing PreToolUse policy-check.sh wiring")
        if "verify_gate.py --harness codex-stop" not in codex_text:
            errors.append("codex/hooks.json missing Stop verify_gate.py wiring")
    else:
        errors.append("Missing home/harnesses/codex/hooks.json")

    vg_cfg = repo_root / ".verify-gate.json"
    if vg_cfg.is_file():
        try:
            data = json.loads(vg_cfg.read_text(encoding="utf-8"))
            if not isinstance(data.get("commands"), list) or not data["commands"]:
                errors.append(".verify-gate.json must contain a non-empty `commands` list")
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in .verify-gate.json: {exc}")
    else:
        errors.append("Missing root .verify-gate.json")


def check_harness_and_guard_files(errors: list[str], repo_root: pathlib.Path = REPO_ROOT) -> int:
    home_nix_path = repo_root / "home.nix"
    if not home_nix_path.is_file():
        errors.append("Missing home.nix")
        return 0

    home_nix = home_nix_path.read_text(encoding="utf-8")
    for ref in EXPECTED_HOME_EXPOSURES:
        target = repo_root / ref.removeprefix("./")
        if not target.exists():
            errors.append(f"Missing expected artifact referenced by home.nix contract: {ref}")
        if ref not in home_nix:
            errors.append(f"home.nix does not expose managed artifact: {ref}")

    for req_doc in REQUIRED_ROOT_DOCS:
        if not (repo_root / req_doc).is_file():
            errors.append(f"Missing required enterprise root artifact: {req_doc}")

    check_live_hook_wiring(errors, repo_root)

    validated = 0
    for json_path in sorted(list((repo_root / "home").rglob("*.json")) + [repo_root / ".verify-gate.json"]):
        if not json_path.is_file():
            continue
        rel = json_path.relative_to(repo_root)
        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in {rel}: {exc}")
            continue
        if not isinstance(data, dict) or not data:
            errors.append(f"Empty or non-object JSON in {rel}")
        validated += 1

    sh_candidates = list((repo_root / "home").rglob("*.sh")) + list((repo_root / "skills").rglob("*.sh"))
    if (repo_root / "templates").is_dir():
        sh_candidates.extend((repo_root / "templates").rglob("*.sh"))
    for sh_path in sorted(sh_candidates):
        proc = subprocess.run(["bash", "-n", str(sh_path)], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            errors.append(f"Shell syntax error in {sh_path.relative_to(repo_root)}: {proc.stderr.strip()}")
        validated += 1

    for rules_path in sorted((repo_root / "home").rglob("*.rules")):
        txt = rules_path.read_text(encoding="utf-8")
        if "prefix_rule(" not in txt:
            errors.append(f"Codex rules file contains no prefix_rule(): {rules_path.relative_to(repo_root)}")
        validated += 1

    return validated


def check_markdown_docs(errors: list[str], repo_root: pathlib.Path = REPO_ROOT) -> list[pathlib.Path]:
    md_files = sorted(
        list(repo_root.glob("*.md"))
        + list(repo_root.glob("home/**/*.md"))
        + list(repo_root.glob("docs/**/*.md"))
        + list(repo_root.glob("skills/**/*.md"))
        + list(repo_root.glob("templates/**/*.md"))
        + list(repo_root.glob("benchmarks/**/*.md"))
        + list(repo_root.glob(".github/**/*.md"))
    )

    link_re = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#([^)]+))?\)")
    for md in md_files:
        rel = md.relative_to(repo_root)
        text = md.read_text(encoding="utf-8")
        stripped = re.sub(r"```.*?```", "", text, flags=re.S)
        for m in link_re.finditer(stripped):
            target_raw, frag = m.group(1).strip(), m.group(2)
            if target_raw.startswith(("http://", "https://", "mailto:", "~/")):
                continue
            target = (md.parent / target_raw).resolve()
            if not target.is_relative_to(repo_root.resolve()):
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


def check_consistency_and_privacy(
    repo_root: pathlib.Path, md_files: list[pathlib.Path], errors: list[str]
) -> None:
    abs_home_re = re.compile(r"(?<![.\w])/home/(?!user\b|\$\{|<)[A-Za-z0-9._-]+")
    token_re = re.compile(
        r"(ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN (?:RSA|OPENSSH|EC|PGP) PRIVATE KEY-----)"
    )

    for md in md_files:
        rel = str(md.relative_to(repo_root))
        text = md.read_text(encoding="utf-8")
        abs_home = abs_home_re.findall(text)
        if abs_home:
            errors.append(f"Potential personal absolute /home path in {rel}: {abs_home}")
        if token_re.search(text):
            errors.append(f"Potential credential token pattern in {rel}")

    text_suffixes = {".py", ".sh", ".json", ".jsonl", ".sql", ".rules", ".nix", ".yml", ".yaml"}
    extra_cfgs = sorted(
        list((repo_root / "home").rglob("*"))
        + list((repo_root / ".github").rglob("*"))
        + (list((repo_root / "templates").rglob("*")) if (repo_root / "templates").is_dir() else [])
        + (list((repo_root / "benchmarks").rglob("*")) if (repo_root / "benchmarks").is_dir() else [])
        + [repo_root / "home.nix", repo_root / "flake.nix", repo_root / ".verify-gate.json"]
    )
    for cfg in extra_cfgs:
        if not cfg.is_file() or "__pycache__" in cfg.parts or cfg.suffix not in text_suffixes:
            continue
        rel = str(cfg.relative_to(repo_root))
        text = cfg.read_text(encoding="utf-8")
        abs_home = abs_home_re.findall(text)
        if abs_home:
            errors.append(f"Potential personal absolute /home path in {rel}: {abs_home}")
        if token_re.search(text):
            errors.append(f"Potential credential token pattern in {rel}")


def validate_repo(repo_root: pathlib.Path = REPO_ROOT) -> tuple[list[str], dict[str, int]]:
    errors: list[str] = []
    agents_lines = check_global_agents(errors, repo_root)
    skills = check_skills(errors, repo_root)
    harness_artifacts = check_harness_and_guard_files(errors, repo_root)
    md_files = check_markdown_docs(errors, repo_root)
    check_consistency_and_privacy(repo_root, md_files, errors)
    stats = {
        "agents_lines": agents_lines,
        "md_files": len(md_files),
        "skills": len(skills),
        "harness_artifacts": harness_artifacts,
    }
    return errors, stats


def main() -> int:
    errors, stats = validate_repo(REPO_ROOT)
    print(
        f"Validated {stats['md_files']} markdown files, {stats['skills']} skills, "
        f"{stats['harness_artifacts']} wired harness/guard files "
        f"(home/AGENTS.md: {stats['agents_lines']} lines)."
    )
    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1

    print("PASS: All structural, hook-wiring, link, SKILL.md, anti-hobbling, and privacy checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
