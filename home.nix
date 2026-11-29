{ config, pkgs, username ? "user", homeDirectory ? "/home/${username}", ... }:

{
  # User identity is supplied at evaluation time via flake arguments (or --impure USER/HOME)
  # rather than hardcoded in tracked version control.
  home.username = username;
  home.homeDirectory = homeDirectory;

  # This value determines the Home Manager release that your configuration is
  # compatible with. This helps avoid breakage when a new Home Manager release
  # introduces backwards incompatible changes.
  #
  # You should not change this value, even if you update Home Manager. If you do
  # want to update the value, then make sure to first check the Home Manager
  # release notes.
  home.stateVersion = "26.05"; # Please read the comment before changing.

  # The home.packages option allows you to install Nix packages into your
  # environment.
  home.packages = [
    # # Adds the 'hello' command to your environment. It prints a friendly
    # # "Hello, world!" when run.
    # pkgs.hello
  ];

  # Home Manager is pretty good at managing dotfiles. The primary way to manage
  # plain files is through 'home.file'.
  home.file = {
    ".claude/CLAUDE.md".source = ./home/AGENTS.md;
    ".codex/AGENTS.md".source = ./home/AGENTS.md;
    ".config/opencode/AGENTS.md".source = ./home/AGENTS.md;
    ".copilot/copilot-instructions.md".source = ./home/AGENTS.md;
    ".gemini/AGENTS.md".source = ./home/AGENTS.md;

    # Antigravity global skill discovery adapter & global PreToolUse safety hook
    ".gemini/config/skills.json".text = builtins.toJSON {
      entries = [
        { path = "${homeDirectory}/.agents/skills"; }
      ];
    };
    ".gemini/config/hooks.json".source = ./home/harnesses/antigravity/hooks.json;

    # Deterministic shared PreToolUse policy guard (~/.config/agent-workflow/guards)
    ".config/agent-workflow/guards/agent_policy_guard.py" = {
      source = ./home/guards/agent_policy_guard.py;
      executable = true;
    };
    ".config/agent-workflow/guards/policy-check.sh" = {
      source = ./home/guards/policy-check.sh;
      executable = true;
    };

    # Harness-specific native guardrails (non-secret additive drop-ins)
    # A directory-level link gives Codex regular .rules files in the Nix-store
    # target; individual Home Manager file links are skipped by auto-discovery.
    ".codex/rules".source = ./home/harnesses/codex/rules;
    ".config/opencode/plugins/dotfiles-policy-guard.js".source = ./home/harnesses/opencode/dotfiles-policy-guard.js;
    ".copilot/hooks/dotfiles-policy-guard.json".source = ./home/harnesses/copilot/dotfiles-policy-guard.json;

    # Cross-harness workflow skills (~/.agents/skills/<name>)
    ".agents/skills/intent-and-contract".source = ./skills/intent-and-contract;
    ".agents/skills/repo-plan-and-execute".source = ./skills/repo-plan-and-execute;
    ".agents/skills/checkpoint-and-handoff".source = ./skills/checkpoint-and-handoff;
    ".agents/skills/evidence-verification".source = ./skills/evidence-verification;
    ".agents/skills/independent-review".source = ./skills/independent-review;
    ".agents/skills/publication-gate".source = ./skills/publication-gate;
  };

  # Home Manager can also manage your environment variables through
  # 'home.sessionVariables'. These will be explicitly sourced when using a
  # shell provided by Home Manager. If you don't want to manage your shell
  # through Home Manager then you have to manually source 'hm-session-vars.sh'
  # located at either
  #
  #  ~/.nix-profile/etc/profile.d/hm-session-vars.sh
  #
  # or
  #
  #  ~/.local/state/nix/profiles/profile/etc/profile.d/hm-session-vars.sh
  #
  # or
  #
  #  /etc/profiles/per-user/<username>/etc/profile.d/hm-session-vars.sh
  #
  home.sessionVariables = {
    # EDITOR = "emacs";
  };

  # Let Home Manager install and manage itself.
  programs.home-manager.enable = true;
}
