{ config, pkgs, username ? "user", homeDirectory ? "/home/${username}", ... }:

let
  # Universal verification, typing, property-testing, and local DS/eval Python runtime
  agentPython = pkgs.python3.withPackages (ps: [
    ps.duckdb
    ps.hypothesis
    ps.mypy
    ps.polars
    ps.pytest
  ]);

  # Local-first coding-agent transcript & token analytics binary (kenn-io/agentsview v0.48.0)
  agentsview = pkgs.stdenvNoCC.mkDerivation rec {
    pname = "agentsview";
    version = "0.48.0";

    src = pkgs.fetchurl {
      url = "https://github.com/kenn-io/agentsview/releases/download/v${version}/agentsview_${version}_linux_amd64.tar.gz";
      sha256 = "4ea250e9de87530d2850ad3903185982db89a99b45d41363458e05cd18f5e5fc";
    };

    sourceRoot = ".";
    installPhase = ''
      mkdir -p $out/bin
      install -m755 agentsview $out/bin/agentsview
    '';
  };

  # Local Git validation proxy binary (kunchenguid/no-mistakes v1.111.0, MIT)
  # Binary is packaged declaratively; the /no-mistakes skill lives strictly in Layer 2 project profiles.
  noMistakes = pkgs.stdenvNoCC.mkDerivation rec {
    pname = "no-mistakes";
    version = "1.111.0";

    src = pkgs.fetchurl {
      url = "https://github.com/kunchenguid/no-mistakes/releases/download/v${version}/no-mistakes-v${version}-linux-amd64.tar.gz";
      sha256 = "61022147dece3ceb3936a6ef5538e6ac841b0be4a7080c039627238ae92da7ac";
    };

    sourceRoot = ".";
    installPhase = ''
      mkdir -p $out/bin
      install -m755 no-mistakes $out/bin/no-mistakes
    '';
  };
in
{
  # Identity is supplied at evaluation time via flake arguments or --impure USER/HOME.
  home.username = username;
  home.homeDirectory = homeDirectory;
  home.stateVersion = "26.05";

  # Layer 1 Global Profile: lean universal CLI, verification, and telemetry stack.
  # Domain-specific tools and skills live strictly in Layer 2 (.agent-env).
  home.packages = with pkgs; [
    agentPython
    agentsview
    duckdb
    fd
    gitleaks
    jq
    noMistakes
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

    # Active Role 2: Codex CLI execpolicy rules AND directly wired ~/.codex/hooks.json (PreToolUse + Stop)
    ".codex/rules".source = ./home/harnesses/codex/rules;
    ".codex/hooks.json".source = ./home/harnesses/codex/hooks.json;

    # Deterministic shared guards: PreToolUse, Stop/Verify (exit 2), MAX_RETRIES=3, Anti-Cheat, Publication Hygiene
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
    ".config/agent-workflow/guards/audit_repo_hygiene.sh" = {
      source = ./home/guards/audit_repo_hygiene.sh;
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

    # Layer 1 telemetry ledger & Layer 2 project environment manager
    ".config/agent-workflow/ops/agent_ops_db.py" = {
      source = ./home/ops/agent_ops_db.py;
      executable = true;
    };
    ".config/agent-workflow/ops/agent_env.py" = {
      source = ./home/ops/agent_env.py;
      executable = true;
    };

    # Layer 1 Global Skills (Lean 5 Universal Skills: 3 Superpowers + 2 Matt Pocock)
    # requesting-code-review & finishing-a-development-branch are replaced by Layer 2 /no-mistakes.
    # verification-before-completion remains global for inner-loop verification before push.
    ".agents/skills/test-driven-development".source = ./vendor/superpowers/skills/test-driven-development;
    ".agents/skills/systematic-debugging".source = ./vendor/superpowers/skills/systematic-debugging;
    ".agents/skills/verification-before-completion".source = ./vendor/superpowers/skills/verification-before-completion;

    # Non-Overlapping Matt Pocock Skills (MIT; grilling replaces deleted brainstorming)
    ".agents/skills/grilling".source = ./vendor/mattpocock/global/grilling;
    ".agents/skills/handoff".source = ./vendor/mattpocock/global/handoff;
  };

  home.sessionVariables = {};
  programs.home-manager.enable = true;
}
