#!/usr/bin/env python3
"""Deterministic two-layer structural, wiring, migration, link, anti-hobbling, and privacy validator."""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
MAX_GLOBAL_AGENTS_LINES = 60
MAX_SKILL_LINES = 500

EXPECTED_GLOBAL_SUPERPOWERS = (
    "test-driven-development",
    "systematic-debugging",
    "verification-before-completion",
)

EXPECTED_GLOBAL_MATTPOCOCK = (
    "grilling",
    "handoff",
)

REMOVED_DUPLICATE_SKILLS = (
    "brainstorming",
    "requesting-code-review",
    "finishing-a-development-branch",
)

EXPECTED_PROJECT_SKILLS = (
    "vendor/lavish-axi/skills/lavish",
    "vendor/no-mistakes/skills/no-mistakes",
    "vendor/superpowers/skills/writing-plans",
    "vendor/superpowers/skills/executing-plans",
    "vendor/superpowers/skills/using-git-worktrees",
    "vendor/superpowers/skills/receiving-code-review",
    "vendor/superpowers/skills/writing-skills",
    "vendor/mattpocock/project/improve-codebase-architecture",
    "vendor/mattpocock/project/domain-modeling",
    "vendor/mattpocock/project/diagnosing-bugs",
)

EXPECTED_HOME_EXPOSURES = (
    "./home/AGENTS.md",
    "./home/guards/agent_policy_guard.py",
    "./home/guards/policy-check.sh",
    "./home/guards/verify_gate.py",
    "./home/guards/retry_breaker.py",
    "./home/guards/anti_cheat_hook.py",
    "./home/guards/audit_repo_hygiene.sh",
    "./home/sandbox/run-bwrap.sh",
    "./home/sandbox/run-container.sh",
    "./home/sandbox/storage-hygiene.sh",
    "./home/ops/agent_ops_db.py",
    "./home/ops/agent_env.py",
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
    "ruff.toml",
    "profiles/skill_policy.json",
    "profiles/agentic-swe/profile.json",
    "profiles/ai-agent-engineering/profile.json",
    "profiles/data-science/profile.json",
    "vendor/PROVENANCE.json",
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
        errors.append(f"home/AGENTS.md exceeds cap: {len(lines)} > {MAX_GLOBAL_AGENTS_LINES} lines")
    if DYNAMIC_PREFIX_RE.search(text):
        errors.append("home/AGENTS.md contains dynamic timestamp (breaks prompt cache)")
    if HOBBLING_RE.search(text):
        errors.append("home/AGENTS.md contains ALL-CAPS hobbling directive (!)")
    return len(lines)


def check_two_layer_skills(errors: list[str], repo_root: pathlib.Path = REPO_ROOT) -> int:
    # Ensure ALL 6 legacy built-in skills have been completely removed (no duplicates!)
    legacy_dir = repo_root / "skills"
    if legacy_dir.exists():
        errors.append("Obsolete legacy skills/ directory still exists; must be fully migrated to vendor/")

    home_nix = (repo_root / "home.nix").read_text(encoding="utf-8")
    if "lavish" in home_nix:
        errors.append("Global pollution: home.nix must NOT expose lavish-axi globally (Layer 2 project-only)")
    if '".agents/skills/no-mistakes"' in home_nix:
        errors.append("Global pollution: home.nix must NOT expose /no-mistakes skill globally (Layer 2 project-only)")
    if "noMistakes" not in home_nix or "no-mistakes-v" not in home_nix:
        errors.append("home.nix must declaratively package pinned kunchenguid/no-mistakes binary")
    for removed in REMOVED_DUPLICATE_SKILLS:
        if (repo_root / "vendor" / "superpowers" / "skills" / removed).exists():
            errors.append(f"Removed overlapping skill still present in vendor/superpowers: {removed}")
        if f'".agents/skills/{removed}"' in home_nix:
            errors.append(f"Removed overlapping skill still exposed in home.nix: {removed}")

    # Verify zero duplicate skills between Layer 1 global_skills and Layer 2 domain mandatory_skills
    policy_path = repo_root / "profiles" / "skill_policy.json"
    if policy_path.is_file():
        policy = json.loads(policy_path.read_text(encoding="utf-8"))
        global_set = set(policy.get("global_skills", []))
        expected_global = set(EXPECTED_GLOBAL_SUPERPOWERS) | set(EXPECTED_GLOBAL_MATTPOCOCK)
        if global_set != expected_global:
            errors.append(
                f"profiles/skill_policy.json global_skills mismatch: {sorted(global_set)} != {sorted(expected_global)}"
            )
        for domain in ("agentic-swe", "ai-agent-engineering", "data-science"):
            pfile = repo_root / "profiles" / domain / "profile.json"
            if pfile.is_file():
                pdata = json.loads(pfile.read_text(encoding="utf-8"))
                mand_names = [s["name"] for s in pdata.get("mandatory_skills", [])]
                if len(mand_names) != len(set(mand_names)):
                    errors.append(f"Duplicate mandatory_skills in profiles/{domain}/profile.json")
                overlap = global_set & set(mand_names)
                if overlap:
                    errors.append(f"Duplicate Layer 1/Layer 2 skills in {domain}: {sorted(overlap)}")

    # Verify unmodified upstream /no-mistakes SKILL.md SHA256 against vendor/PROVENANCE.json
    prov_path = repo_root / "vendor" / "PROVENANCE.json"
    nm_skill = repo_root / "vendor" / "no-mistakes" / "skills" / "no-mistakes" / "SKILL.md"
    if prov_path.is_file() and nm_skill.is_file():
        import hashlib

        prov = json.loads(prov_path.read_text(encoding="utf-8"))
        expected_sha = prov.get("sources", {}).get("kunchenguid/no-mistakes", {}).get("unmodified_upstream_skill_sha256")
        actual_sha = hashlib.sha256(nm_skill.read_bytes()).hexdigest()
        if expected_sha and actual_sha != expected_sha:
            errors.append(f"Upstream /no-mistakes SKILL.md modified ({actual_sha} != {expected_sha}); edits forbidden")

    skill_count = 0
    for sk in EXPECTED_GLOBAL_SUPERPOWERS:
        sk_file = repo_root / "vendor" / "superpowers" / "skills" / sk / "SKILL.md"
        if not sk_file.is_file():
            errors.append(f"Missing migrated Superpowers skill: {sk_file.relative_to(repo_root)}")
        elif f"./vendor/superpowers/skills/{sk}" not in home_nix:
            errors.append(f"home.nix missing Layer 1 Superpowers exposure: {sk}")
        else:
            if len(sk_file.read_text(encoding="utf-8").splitlines()) >= MAX_SKILL_LINES:
                errors.append(f"SKILL.md exceeds {MAX_SKILL_LINES} lines: {sk_file.relative_to(repo_root)}")
            skill_count += 1

    for sk in EXPECTED_GLOBAL_MATTPOCOCK:
        sk_file = repo_root / "vendor" / "mattpocock" / "global" / sk / "SKILL.md"
        if not sk_file.is_file():
            errors.append(f"Missing migrated Matt Pocock global skill: {sk_file.relative_to(repo_root)}")
        elif f"./vendor/mattpocock/global/{sk}" not in home_nix:
            errors.append(f"home.nix missing Layer 1 Matt Pocock exposure: {sk}")
        else:
            skill_count += 1

    for rel in EXPECTED_PROJECT_SKILLS:
        sk_file = repo_root / rel / "SKILL.md"
        if not sk_file.is_file():
            errors.append(f"Missing Layer 2 project skill source: {rel}/SKILL.md")
        else:
            skill_count += 1

    return skill_count


def check_live_hook_wiring(errors: list[str], repo_root: pathlib.Path = REPO_ROOT) -> None:
    home_nix = (repo_root / "home.nix").read_text(encoding="utf-8")
    if '".codex/hooks.json".source = ./home/harnesses/codex/hooks.json;' not in home_nix:
        errors.append("home.nix must wire .codex/hooks.json directly to ~/.codex/hooks.json")

    agy_hooks = repo_root / "home" / "harnesses" / "antigravity" / "hooks.json"
    if agy_hooks.is_file():
        t = agy_hooks.read_text(encoding="utf-8")
        if "policy-check.sh --harness agy" not in t:
            errors.append("antigravity/hooks.json missing PreToolUse policy-check.sh wiring")
        if "verify_gate.py --harness agy-stop" not in t:
            errors.append("antigravity/hooks.json missing Stop verify_gate.py wiring")
    else:
        errors.append("Missing home/harnesses/antigravity/hooks.json")

    codex_hooks = repo_root / "home" / "harnesses" / "codex" / "hooks.json"
    if codex_hooks.is_file():
        t = codex_hooks.read_text(encoding="utf-8")
        if "policy-check.sh --harness codex" not in t:
            errors.append("codex/hooks.json missing PreToolUse policy-check.sh wiring")
        if "verify_gate.py --harness codex-stop" not in t:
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
            errors.append(f"Missing expected artifact referenced by home.nix: {ref}")
        if ref not in home_nix:
            errors.append(f"home.nix does not expose managed artifact: {ref}")

    for req_doc in REQUIRED_ROOT_DOCS:
        if not (repo_root / req_doc).is_file():
            errors.append(f"Missing required platform artifact: {req_doc}")

    check_live_hook_wiring(errors, repo_root)

    validated = 0
    json_files = (
        list((repo_root / "home").rglob("*.json"))
        + list((repo_root / "profiles").rglob("*.json"))
        + [repo_root / ".verify-gate.json", repo_root / "vendor" / "PROVENANCE.json"]
    )
    for json_path in sorted(json_files):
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

    sh_candidates = list((repo_root / "home").rglob("*.sh"))
    if (repo_root / "templates").is_dir():
        sh_candidates.extend((repo_root / "templates").rglob("*.sh"))
    for sh_path in sorted(sh_candidates):
        proc = subprocess.run(["bash", "-n", str(sh_path)], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            errors.append(f"Shell syntax error in {sh_path.relative_to(repo_root)}: {proc.stderr.strip()}")
        validated += 1

    for rules_path in sorted((repo_root / "home").rglob("*.rules")):
        if "prefix_rule(" not in rules_path.read_text(encoding="utf-8"):
            errors.append(f"Codex rules file contains no prefix_rule(): {rules_path.relative_to(repo_root)}")
        validated += 1

    return validated


def check_markdown_docs(errors: list[str], repo_root: pathlib.Path = REPO_ROOT) -> list[pathlib.Path]:
    md_files = sorted(
        list(repo_root.glob("*.md"))
        + list(repo_root.glob("home/**/*.md"))
        + list(repo_root.glob("docs/**/*.md"))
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

    text_suffixes = {".py", ".sh", ".json", ".jsonl", ".sql", ".rules", ".nix", ".yml", ".yaml", ".toml"}
    extra_cfgs = sorted(
        list((repo_root / "home").rglob("*"))
        + list((repo_root / "profiles").rglob("*"))
        + list((repo_root / ".github").rglob("*"))
        + (list((repo_root / "templates").rglob("*")) if (repo_root / "templates").is_dir() else [])
        + (list((repo_root / "benchmarks").rglob("*")) if (repo_root / "benchmarks").is_dir() else [])
        + [repo_root / "home.nix", repo_root / "flake.nix", repo_root / ".verify-gate.json", repo_root / "ruff.toml"]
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
    skills_count = check_two_layer_skills(errors, repo_root)
    harness_artifacts = check_harness_and_guard_files(errors, repo_root)
    md_files = check_markdown_docs(errors, repo_root)
    check_consistency_and_privacy(repo_root, md_files, errors)
    stats = {
        "agents_lines": agents_lines,
        "md_files": len(md_files),
        "skills": skills_count,
        "harness_artifacts": harness_artifacts,
    }
    return errors, stats


def main() -> int:
    errors, stats = validate_repo(REPO_ROOT)
    print(
        f"Validated {stats['md_files']} markdown files, {stats['skills']} two-layer skills, "
        f"{stats['harness_artifacts']} wired harness/profile/guard files "
        f"(home/AGENTS.md: {stats['agents_lines']} lines)."
    )
    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1

    print("PASS: All structural, two-layer migration, hook-wiring, link, anti-hobbling, and privacy checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
