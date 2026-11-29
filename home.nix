{ config, pkgs, username ? "user", homeDirectory ? "/home/${username}", ... }:

let
  agentPython = pkgs.python3.withPackages (ps: [
    ps.duckdb
    ps.polars
    ps.pytest
  ]);
in
{
  # Identity is supplied at evaluation time via flake arguments or --impure USER/HOME.
  home.username = username;
  home.homeDirectory = homeDirectory;
  home.stateVersion = "26.05";

  # Declarative user-space CLI, lint, eval, and local data-science stack (zero pacman/sudo).
  home.packages = with pkgs; [
    agentPython
    duckdb
    fd
    gitleaks
    jq
    ripgrep
    ruff
    sqlite
    tmux
  ];

  # Strictly 2 active harnesses: Antigravity (Primary Builder) + Codex CLI (Fresh-Context Validator).
  home.file = {
    # Canonical static global instructions (<= 60 lines, append-only cache prefix)
    ".gemini/AGENTS.md".source = ./home/AGENTS.md;
    ".codex/AGENTS.md".source = ./home/AGENTS.md;

    # Active Role 1: Antigravity global skill discovery & wired PreToolUse + Stop hooks
    ".gemini/config/skills.json".text = builtins.toJSON {
      entries = [
        { path = "${homeDirectory}/.agents/skills"; }
      ];
    };
    ".gemini/config/hooks.json".source = ./home/harnesses/antigravity/hooks.json;

    # Active Role 2: Codex CLI execpolicy rules (directory-level link for auto-discovery)
    # and wired PreToolUse + Stop hooks blueprint
    ".codex/rules".source = ./home/harnesses/codex/rules;
    ".config/agent-workflow/harnesses/codex/hooks.json".source = ./home/harnesses/codex/hooks.json;

    # Deterministic shared guards: PreToolUse, Stop/Verify (exit 2), MAX_RETRIES=3, Anti-Cheat
    ".config/agent-workflow/guards/agent_policy_guard.py" = {
      source = ./home/guards/agent_policy_guard.py;
      executable = true;
    };
    ".config/agent-workflow/guards/policy-check.sh" = {
      source = ./home/guards/policy-check.sh;
      executable = true;
    };
    ".config/agent-workflow/guards/verify_gate.py" = {
      source = ./home/guards/verify_gate.py;
      executable = true;
    };
    ".config/agent-workflow/guards/retry_breaker.py" = {
      source = ./home/guards/retry_breaker.py;
      executable = true;
    };
    ".config/agent-workflow/guards/anti_cheat_hook.py" = {
      source = ./home/guards/anti_cheat_hook.py;
      executable = true;
    };

    # Local OS/cgroup v2 & rootless container sandbox wrappers + storage hygiene
    ".config/agent-workflow/sandbox/run-bwrap.sh" = {
      source = ./home/sandbox/run-bwrap.sh;
      executable = true;
    };
    ".config/agent-workflow/sandbox/run-container.sh" = {
      source = ./home/sandbox/run-container.sh;
      executable = true;
    };
    ".config/agent-workflow/sandbox/storage-hygiene.sh" = {
      source = ./home/sandbox/storage-hygiene.sh;
      executable = true;
    };

    # Local SQLite 5-metric token telemetry & trace ledger (~/.local/share/agent-ops/)
    ".config/agent-workflow/ops/agent_ops_db.py" = {
      source = ./home/ops/agent_ops_db.py;
      executable = true;
    };

    # Progressive-disclosure portable skills (~/.agents/skills/<name>)
    ".agents/skills/intent-and-contract".source = ./skills/intent-and-contract;
    ".agents/skills/repo-plan-and-execute".source = ./skills/repo-plan-and-execute;
    ".agents/skills/checkpoint-and-handoff".source = ./skills/checkpoint-and-handoff;
    ".agents/skills/evidence-verification".source = ./skills/evidence-verification;
    ".agents/skills/independent-review".source = ./skills/independent-review;
    ".agents/skills/publication-gate".source = ./skills/publication-gate;
  };

  home.sessionVariables = {};
  programs.home-manager.enable = true;
}
