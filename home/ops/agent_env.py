#!/usr/bin/env python3
"""Two-Layer Agent Project Environment Manager (virtualenv-style capability isolation).

Manages isolated Layer 2 project environments for three distinct domains:
  - swe
  - agent
  - ds

Enforces:
  - Deterministic skill priority (explicit project policy > domain mandatory > optional > audited discovery)
  - Hard domain exclusions (e.g., lavish-axi is adopted for swe & agent and FORBIDDEN in ds)
  - Mutual-exclusion conflict groups (e.g., frontend-design XOR design-taste-frontend)
  - Zero duplicate installation of global skills
  - Pre-install security auditing and SHA256 provenance lockfile (.agent-env/skill-lock.json)
  - Activation/deactivation shell scripts isolating PATH and skill discovery per project
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import re
import shutil
import sys
from typing import Any

DOMAINS = ("swe", "agent", "ds")
LAVISH_PINNED_VERSION = "0.1.99"


def resolve_dotfiles_root(override: str | None = None) -> pathlib.Path:
    if override:
        return pathlib.Path(override).expanduser().resolve()
    here = pathlib.Path(__file__).resolve()
    # Inside repo: repo-root -> home/ops/agent_env.py -> parents[2]
    if (here.parents[2] / "profiles" / "skill_policy.json").is_file():
        return here.parents[2]
    # Symlinked via Home Manager: resolve realpath in ~/.dotfiles or default checkout
    default_link = pathlib.Path.home() / ".dotfiles"
    if default_link.exists() and (default_link.resolve() / "profiles" / "skill_policy.json").is_file():
        return default_link.resolve()
    raise FileNotFoundError("Unable to locate dotfiles root containing profiles/skill_policy.json; pass --dotfiles-root")


def load_json(path: pathlib.Path) -> dict[str, Any]:
    return dict(json.loads(path.read_text(encoding="utf-8")))


def sha256_dir(directory: pathlib.Path) -> str:
    h = hashlib.sha256()
    for p in sorted(directory.rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(directory)).encode("utf-8"))
            h.update(p.read_bytes())
    return h.hexdigest()


def audit_skill_directory(skill_dir: pathlib.Path, policy: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    manifest = skill_dir / "SKILL.md"
    if not manifest.is_file():
        return [f"Missing SKILL.md in {skill_dir}"]
    text = manifest.read_text(encoding="utf-8", errors="ignore")
    if len(text.splitlines()) >= 500:
        errors.append(f"SKILL.md exceeds 500 lines ({len(text.splitlines())})")
    if not re.match(r"^---\n.*?\n---", text, flags=re.S):
        errors.append("Missing YAML frontmatter in SKILL.md")
    for pat in policy.get("security_audit_blocked_patterns", []):
        if re.search(pat, text, flags=re.IGNORECASE):
            errors.append(f"Security audit blocked pattern `{pat}` in {manifest}")
    return errors


def _find_cached_lavish_node_modules() -> pathlib.Path | None:
    """Locate a verified host npm cache containing pinned lavish-axi@LAVISH_PINNED_VERSION."""
    home = pathlib.Path.home()
    candidates: list[pathlib.Path] = []
    npx_root = home / ".npm" / "_npx"
    if npx_root.is_dir():
        candidates.extend(sorted(npx_root.glob("*/node_modules")))
    mise_node = home / ".local" / "share" / "mise" / "installs" / "node"
    if mise_node.is_dir():
        candidates.extend(sorted(mise_node.glob("*/lib/node_modules")))
    for nm_dir in candidates:
        pkg_json = nm_dir / "lavish-axi" / "package.json"
        cli_mjs = nm_dir / "lavish-axi" / "dist" / "cli.mjs"
        if not pkg_json.is_file() or not cli_mjs.is_file():
            continue
        try:
            meta = json.loads(pkg_json.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if meta.get("name") == "lavish-axi" and meta.get("version") == LAVISH_PINNED_VERSION:
            return nm_dir
    return None


def _materialize_lavish_pkg(env_dir: pathlib.Path) -> pathlib.Path | None:
    """Copy pinned lavish-axi runtime bundle into <project>/.agent-env/pkg/ for offline sandbox use."""
    dst_nm = env_dir / "pkg" / "node_modules"
    dst_pkg_json = dst_nm / "lavish-axi" / "package.json"
    dst_cli = dst_nm / "lavish-axi" / "dist" / "cli.mjs"
    if dst_pkg_json.is_file() and dst_cli.is_file():
        try:
            meta = json.loads(dst_pkg_json.read_text(encoding="utf-8"))
            if meta.get("version") == LAVISH_PINNED_VERSION:
                return dst_cli
        except (OSError, json.JSONDecodeError):
            pass

    src_nm = _find_cached_lavish_node_modules()
    if src_nm is None:
        return None
    if dst_nm.exists():
        shutil.rmtree(dst_nm)
    dst_nm.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src_nm, dst_nm, symlinks=True, ignore=shutil.ignore_patterns(".bin"))
    return dst_cli if dst_cli.is_file() else None


def _write_lavish_shim(bin_dir: pathlib.Path, dotfiles_root: pathlib.Path | None = None) -> pathlib.Path:
    bin_dir.mkdir(parents=True, exist_ok=True)
    env_dir = bin_dir.parent
    _materialize_lavish_pkg(env_dir)

    shim = bin_dir / "lavish-axi"
    shim.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"\n'
        'PROJECT_ROOT="$(cd -- "${SCRIPT_DIR}/../.." && pwd -P)"\n'
        'CUR_PWD="$(pwd -P)"\n'
        'FIRST_ARG="${1:-}"\n'
        'case "$FIRST_ARG" in\n'
        '  ""|--help|-h|--version|-v|design|playbook|libraries|stop)\n'
        "    ;;\n"
        "  *)\n"
        '    if [[ "$CUR_PWD" != "$PROJECT_ROOT" && "$CUR_PWD" != "$PROJECT_ROOT/"* ]]; then\n'
        '      echo "AGENT_ENV_BLOCKED: lavish-axi session commands must run inside owning Layer 2 project ($PROJECT_ROOT, e.g. its dedicated tmux session), not from $CUR_PWD" >&2\n'
        "      exit 2\n"
        "    fi\n"
        "    ;;\n"
        "esac\n"
        'ARGS=("$@")\n'
        'if [[ "$FIRST_ARG" == "poll" ]]; then\n'
        "  HAS_OWNER=0\n"
        '  for a in "${ARGS[@]}"; do\n'
        '    if [[ "$a" == "--owner" || "$a" == --owner=* ]]; then\n'
        "      HAS_OWNER=1\n"
        "      break\n"
        "    fi\n"
        "  done\n"
        '  if [[ "$HAS_OWNER" -eq 0 ]]; then\n'
        '    AUTO_OWNER="$(basename "$PROJECT_ROOT")"\n'
        '    if [[ -n "${TMUX:-}" ]] && command -v tmux >/dev/null 2>&1; then\n'
        '      TMUX_SESS="$(tmux display-message -p "#S" 2>/dev/null || true)"\n'
        '      [[ -n "$TMUX_SESS" ]] && AUTO_OWNER="$TMUX_SESS"\n'
        "    fi\n"
        '    ARGS+=(--owner "$AUTO_OWNER")\n'
        "  fi\n"
        "fi\n"
        'LOCAL_CLI="${SCRIPT_DIR}/../pkg/node_modules/lavish-axi/dist/cli.mjs"\n'
        'NODE_BIN="$(command -v node 2>/dev/null || true)"\n'
        'if [[ -z "$NODE_BIN" && -x /usr/bin/node ]]; then\n'
        '  NODE_BIN="/usr/bin/node"\n'
        "fi\n"
        'if [[ -n "$NODE_BIN" && -f "$LOCAL_CLI" ]]; then\n'
        '  exec "$NODE_BIN" "$LOCAL_CLI" "${ARGS[@]}"\n'
        "fi\n"
        f'exec npx -y "lavish-axi@{LAVISH_PINNED_VERSION}" "${{ARGS[@]}}"\n',
        encoding="utf-8",
    )
    shim.chmod(0o755)

    if dotfiles_root is not None:
        lint_src = dotfiles_root / "home" / "ops" / "lavish_lint.py"
        if lint_src.is_file():
            lint_dst = bin_dir / "lavish-lint"
            shutil.copy2(lint_src, lint_dst)
            lint_dst.chmod(0o755)
    return shim


def _write_agent_browser_shim(bin_dir: pathlib.Path) -> pathlib.Path:
    bin_dir.mkdir(parents=True, exist_ok=True)
    shim = bin_dir / "agent-browser"
    shim.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'exec npx -y agent-browser "$@"\n',
        encoding="utf-8",
    )
    shim.chmod(0o755)
    return shim


def _write_activate_script(
    project_dir: pathlib.Path,
    domain: str,
    forbidden_tools: list[str] | None = None,
    visual_editor: str | None = None,
) -> pathlib.Path:
    env_dir = project_dir / ".agent-env"
    env_dir.mkdir(parents=True, exist_ok=True)
    script = env_dir / "activate.sh"
    forb = forbidden_tools or []
    guard_funcs = "\n".join(
        f"{t}() {{ echo 'AGENT_ENV_BLOCKED: {t} is strictly forbidden in domain {domain}' >&2; return 2; }}"
        for t in forb
    )
    unset_funcs = "\n".join(f"  unset -f {t} 2>/dev/null || true" for t in forb)
    editor_export = (
        f'export AGENT_VISUAL_EDITOR="{visual_editor}"\n'
        'export LAVISH_AXI_HOST="${LAVISH_AXI_HOST:-127.0.0.1}"\n'
        if visual_editor == "lavish-axi"
        else (f'export AGENT_VISUAL_EDITOR="{visual_editor}"\n' if visual_editor else "")
    )
    script.write_text(
        "#!/usr/bin/env bash\n"
        "# Source this file to activate isolated Layer 2 agent capabilities for this project:\n"
        "#   source .agent-env/activate.sh\n"
        'if [[ -n "${_AGENT_ENV_OLD_PATH:-}" ]]; then\n'
        '  export PATH="${_AGENT_ENV_OLD_PATH}"\n'
        "fi\n"
        'export _AGENT_ENV_OLD_PATH="${PATH}"\n'
        f'export AGENT_ENV_PROJECT="{project_dir}"\n'
        f'export AGENT_ENV_DOMAIN="{domain}"\n'
        f'export AGENT_PROJECT_SKILLS_DIR="{project_dir}/.agents/skills"\n'
        f"{editor_export}"
        f'export PATH="{project_dir}/.agent-env/bin:${{PATH}}"\n'
        f"{guard_funcs}\n"
        "agent_env_deactivate() {\n"
        '  if [[ -n "${_AGENT_ENV_OLD_PATH:-}" ]]; then\n'
        '    export PATH="${_AGENT_ENV_OLD_PATH}"\n'
        "    unset _AGENT_ENV_OLD_PATH\n"
        "  fi\n"
        f"{unset_funcs}\n"
        "  unset AGENT_ENV_PROJECT AGENT_ENV_DOMAIN AGENT_PROJECT_SKILLS_DIR AGENT_VISUAL_EDITOR\n"
        "  unset -f agent_env_deactivate\n"
        "}\n",
        encoding="utf-8",
    )
    script.chmod(0o755)
    return script


def init_project(
    project_dir: pathlib.Path,
    domain: str,
    dotfiles_root: pathlib.Path,
    with_web: bool = False,
    ui_skill: str | None = None,
) -> dict[str, Any]:
    if domain not in DOMAINS:
        raise ValueError(f"Unsupported domain `{domain}` (expected one of {DOMAINS})")

    policy = load_json(dotfiles_root / "profiles" / "skill_policy.json")
    profile = load_json(dotfiles_root / "profiles" / domain / "profile.json")
    project_dir = project_dir.resolve()
    project_dir.mkdir(parents=True, exist_ok=True)

    skills_dir = project_dir / ".agents" / "skills"
    bin_dir = project_dir / ".agent-env" / "bin"
    skills_dir.mkdir(parents=True, exist_ok=True)
    bin_dir.mkdir(parents=True, exist_ok=True)

    installed_tools: list[str] = list(profile.get("mandatory_tools", []))
    if with_web:
        if "agent-browser" in profile.get("forbidden_tools", []):
            raise PermissionError(f"Policy violation: `agent-browser` (--with-web) is forbidden in domain `{domain}`")
        if "agent-browser" not in installed_tools:
            installed_tools.append("agent-browser")

    if ui_skill:
        if ui_skill in profile.get("forbidden_skills", []):
            raise PermissionError(f"Policy violation: `{ui_skill}` is forbidden in domain `{domain}`")
        if ui_skill not in policy.get("conflict_groups", {}).get("ui-design", []):
            raise ValueError(f"Unknown UI skill `{ui_skill}`")

    # Enforce hard exclusion of lavish-axi in forbidden domains
    if "lavish-axi" in installed_tools and "lavish-axi" in profile.get("forbidden_tools", []):
        raise PermissionError(f"Policy violation: lavish-axi is forbidden in domain `{domain}`")

    # Install project-scoped CLI shims ONLY when permitted by domain profile
    shims: list[str] = []
    if "lavish-axi" in installed_tools:
        _write_lavish_shim(bin_dir, dotfiles_root=dotfiles_root)
        shims.append("lavish-axi")
        if (bin_dir / "lavish-lint").is_file():
            shims.append("lavish-lint")
    if "agent-browser" in installed_tools:
        _write_agent_browser_shim(bin_dir)
        shims.append("agent-browser")

    # Install mandatory project-scoped skills with security audit + provenance
    lock_entries: dict[str, Any] = {}
    for entry in profile.get("mandatory_skills", []):
        name = entry["name"]
        if name in policy.get("global_skills", []):
            raise ValueError(f"Duplicate skill blocked: `{name}` is already installed in Layer 1 global profile")
        if name in profile.get("forbidden_skills", []):
            raise PermissionError(f"Policy violation: `{name}` is forbidden in domain `{domain}`")
        src = dotfiles_root / entry["source_rel"]
        audit_errs = audit_skill_directory(src, policy)
        if audit_errs:
            raise ValueError(f"Security audit failed for `{name}`: {audit_errs}")
        dst = skills_dir / name
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        lock_entries[name] = {
            "scope": "project",
            "domain": domain,
            "repo": entry["repo"],
            "license": entry["license"],
            "sha256": sha256_dir(dst),
            "installed_utc": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        }

    # Write project-local discovery & verification configs
    gemini_cfg = project_dir / ".gemini" / "config"
    gemini_cfg.mkdir(parents=True, exist_ok=True)
    (gemini_cfg / "skills.json").write_text(
        json.dumps(
            {
                "entries": [
                    {"path": str(skills_dir)},
                    {"path": str(pathlib.Path.home() / ".agents" / "skills")},
                ]
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    codex_dir = project_dir / ".codex"
    codex_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(dotfiles_root / "home" / "harnesses" / "codex" / "hooks.json", codex_dir / "hooks.json")

    if not (project_dir / ".verify-gate.json").exists():
        (project_dir / ".verify-gate.json").write_text(
            json.dumps(profile["default_verify_gate"], indent=2) + "\n",
            encoding="utf-8",
        )

    env_manifest = {
        "schema_version": "1.0.0",
        "domain": domain,
        "default_visual_artifact_editor": profile.get("default_visual_artifact_editor"),
        "skill_priority": profile.get("skill_priority", sorted(lock_entries.keys())),
        "installed_tools": installed_tools,
        "installed_shims": shims,
        "installed_skills": sorted(lock_entries.keys()),
        "forbidden_tools": profile.get("forbidden_tools", []),
        "forbidden_skills": profile.get("forbidden_skills", []),
        "permissions": profile.get("permissions", {}),
        "selected_ui_skill": ui_skill,
    }
    (project_dir / ".agent-env.json").write_text(json.dumps(env_manifest, indent=2) + "\n", encoding="utf-8")
    (project_dir / ".agent-env" / "skill-lock.json").write_text(
        json.dumps({"domain": domain, "skills": lock_entries}, indent=2) + "\n",
        encoding="utf-8",
    )
    _write_activate_script(
        project_dir,
        domain,
        forbidden_tools=profile.get("forbidden_tools", []),
        visual_editor=profile.get("default_visual_artifact_editor"),
    )
    return env_manifest


def add_skill(
    project_dir: pathlib.Path,
    skill_name: str,
    source_dir: pathlib.Path,
    dotfiles_root: pathlib.Path,
    repo_ref: str = "local",
    license_id: str = "MIT",
) -> dict[str, Any]:
    project_dir = project_dir.resolve()
    manifest_path = project_dir / ".agent-env.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Not an initialized agent-env project: {project_dir}")

    env = load_json(manifest_path)
    policy = load_json(dotfiles_root / "profiles" / "skill_policy.json")

    if skill_name in env.get("forbidden_skills", []) or skill_name in policy.get("globally_rejected_candidates", {}):
        raise PermissionError(f"Policy violation: skill `{skill_name}` is forbidden in domain `{env['domain']}`")
    if skill_name in policy.get("global_skills", []):
        raise PermissionError(f"Duplicate skill blocked: `{skill_name}` already exists in Layer 1 global profile")

    installed = set(env.get("installed_skills", []))
    for grp_name, members in policy.get("conflict_groups", {}).items():
        if skill_name in members:
            conflicts = [m for m in members if m != skill_name and m in installed]
            if conflicts:
                raise PermissionError(
                    f"Conflict group `{grp_name}` violation: cannot install `{skill_name}` alongside {conflicts}"
                )

    audit_errs = audit_skill_directory(source_dir, policy)
    if audit_errs:
        raise ValueError(f"Pre-install security audit failed for `{skill_name}`: {audit_errs}")

    dst = project_dir / ".agents" / "skills" / skill_name
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(source_dir, dst)

    lock_path = project_dir / ".agent-env" / "skill-lock.json"
    lock = load_json(lock_path) if lock_path.is_file() else {"domain": env["domain"], "skills": {}}
    lock["skills"][skill_name] = {
        "scope": "project",
        "domain": env["domain"],
        "repo": repo_ref,
        "license": license_id,
        "sha256": sha256_dir(dst),
        "installed_utc": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
    }
    lock_path.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")

    env["installed_skills"] = sorted(installed | {skill_name})
    manifest_path.write_text(json.dumps(env, indent=2) + "\n", encoding="utf-8")
    return lock["skills"][skill_name]


def add_tool(project_dir: pathlib.Path, tool_name: str) -> dict[str, Any]:
    project_dir = project_dir.resolve()
    manifest_path = project_dir / ".agent-env.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Not an initialized agent-env project: {project_dir}")
    env = load_json(manifest_path)
    if tool_name in env.get("forbidden_tools", []):
        raise PermissionError(f"Policy violation: tool `{tool_name}` is strictly forbidden in domain `{env['domain']}`")
    tools = list(env.get("installed_tools", []))
    if tool_name not in tools:
        tools.append(tool_name)
    env["installed_tools"] = tools
    if tool_name == "lavish-axi":
        _write_lavish_shim(project_dir / ".agent-env" / "bin")
        if "lavish-axi" not in env.get("installed_shims", []):
            env.setdefault("installed_shims", []).append("lavish-axi")
    manifest_path.write_text(json.dumps(env, indent=2) + "\n", encoding="utf-8")
    return env


def verify_isolation(project_dir: pathlib.Path, dotfiles_root: pathlib.Path) -> tuple[bool, list[str]]:
    project_dir = project_dir.resolve()
    errors: list[str] = []
    manifest_path = project_dir / ".agent-env.json"
    lock_path = project_dir / ".agent-env" / "skill-lock.json"
    if not manifest_path.is_file():
        return False, ["Missing .agent-env.json"]

    env = load_json(manifest_path)
    policy = load_json(dotfiles_root / "profiles" / "skill_policy.json")
    skills_dir = project_dir / ".agents" / "skills"
    bin_dir = project_dir / ".agent-env" / "bin"

    # 1. Check forbidden tools, shims & offline bundles
    pkg_dir = project_dir / ".agent-env" / "pkg"
    for ftool in env.get("forbidden_tools", []):
        if ftool in env.get("installed_tools", []) or (bin_dir / ftool).exists():
            errors.append(f"Forbidden tool `{ftool}` leaked into domain `{env['domain']}`")
        if ftool == "lavish-axi" and (
            (pkg_dir / "node_modules" / "lavish-axi").exists() or (bin_dir / "lavish-lint").exists()
        ):
            errors.append(f"Forbidden lavish offline bundle/linter leaked into domain `{env['domain']}`")

    # 2. Check forbidden skills & global duplicates
    present_skills = {p.name for p in skills_dir.iterdir() if p.is_dir()} if skills_dir.is_dir() else set()
    for sk in sorted(present_skills):
        if sk in env.get("forbidden_skills", []):
            errors.append(f"Forbidden skill `{sk}` present in domain `{env['domain']}`")
        if sk in policy.get("global_skills", []):
            errors.append(f"Duplicate global skill `{sk}` installed in Layer 2 project")

    # 3. Check conflict groups
    for grp, members in policy.get("conflict_groups", {}).items():
        active = [m for m in members if m in present_skills]
        if len(active) > 1:
            errors.append(f"Conflict group `{grp}` has multiple active skills: {active}")

    # 4. Check skill-lock SHA256 integrity
    if lock_path.is_file():
        lock = load_json(lock_path)
        for sk, meta in lock.get("skills", {}).items():
            sk_path = skills_dir / sk
            if not sk_path.is_dir():
                errors.append(f"Locked skill `{sk}` missing from {skills_dir}")
            elif sha256_dir(sk_path) != meta.get("sha256"):
                errors.append(f"Locked skill `{sk}` SHA256 mismatch (tampered)")

    # 5. Confirm lavish is NEVER in Layer 1 global profile
    global_skills_root = pathlib.Path.home() / ".agents" / "skills"
    for gname in ("lavish", "lavish-workflow"):
        if (global_skills_root / gname).exists():
            errors.append(f"Global pollution detected: `{gname}` must NOT exist in ~/.agents/skills/")

    return (len(errors) == 0), errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dotfiles-root", default=None, help="Path to dotfiles repository")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("--project", required=True)
    p_init.add_argument("--domain", choices=list(DOMAINS), required=True)
    p_init.add_argument("--with-web", action="store_true")
    p_init.add_argument("--ui-skill", default=None)

    p_act = sub.add_parser("activate")
    p_act.add_argument("--project", required=True)

    p_st = sub.add_parser("status")
    p_st.add_argument("--project", required=True)

    p_as = sub.add_parser("add-skill")
    p_as.add_argument("--project", required=True)
    p_as.add_argument("--skill", required=True)
    p_as.add_argument("--source", required=True)
    p_as.add_argument("--repo", default="local")
    p_as.add_argument("--license", default="MIT")

    p_at = sub.add_parser("add-tool")
    p_at.add_argument("--project", required=True)
    p_at.add_argument("--tool", required=True)

    p_ver = sub.add_parser("verify-isolation")
    p_ver.add_argument("--project", required=True)

    args = parser.parse_args(argv)
    df_root = resolve_dotfiles_root(args.dotfiles_root)

    try:
        if args.command == "init":
            res = init_project(
                pathlib.Path(args.project), args.domain, df_root, with_web=args.with_web, ui_skill=args.ui_skill
            )
            print(json.dumps(res, indent=2))
            return 0
        if args.command == "activate":
            act = pathlib.Path(args.project).resolve() / ".agent-env" / "activate.sh"
            if not act.is_file():
                print(f"Missing {act}; run `agent_env.py init` first", file=sys.stderr)
                return 2
            print(act.read_text(encoding="utf-8"))
            return 0
        if args.command == "status":
            mp = pathlib.Path(args.project).resolve() / ".agent-env.json"
            if not mp.is_file():
                print(json.dumps({"initialized": False}))
                return 2
            print(mp.read_text(encoding="utf-8"))
            return 0
        if args.command == "add-skill":
            res = add_skill(
                pathlib.Path(args.project),
                args.skill,
                pathlib.Path(args.source),
                df_root,
                repo_ref=args.repo,
                license_id=args.license,
            )
            print(json.dumps(res, indent=2))
            return 0
        if args.command == "add-tool":
            res = add_tool(pathlib.Path(args.project), args.tool)
            print(json.dumps(res, indent=2))
            return 0
        if args.command == "verify-isolation":
            ok, errs = verify_isolation(pathlib.Path(args.project), df_root)
            print(json.dumps({"isolated": ok, "errors": errs}, indent=2))
            return 0 if ok else 2
    except (PermissionError, ValueError, FileNotFoundError) as exc:
        print(f"AGENT_ENV_BLOCKED (exit 2): {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
