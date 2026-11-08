{
  description = "Linux dotfiles for Omarchy - Home Manager";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";

    home-manager = {
      url = "github:nix-community/home-manager/release-26.05";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs = { nixpkgs, home-manager, ... }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};

      # Reusable Home Manager constructor separating public modules from host-local identity.
      mkHome =
        { username
        , homeDirectory ? "/home/${username}"
        , extraModules ? [ ]
        }:
        home-manager.lib.homeManagerConfiguration {
          inherit pkgs;
          extraSpecialArgs = { inherit username homeDirectory; };
          modules = [ ./home.nix ] ++ extraModules;
        };

      # Under --impure, reads active USER/HOME from the environment without storing them in Git.
      # Under pure evaluation (e.g. CI or nix flake check), falls back safely to generic defaults.
      envUser = builtins.getEnv "USER";
      envHome = builtins.getEnv "HOME";
      resolvedUser = if envUser != "" then envUser else "user";
      resolvedHome = if envHome != "" then envHome else "/home/${resolvedUser}";
    in
    {
      lib = { inherit mkHome; };

      homeConfigurations.default = mkHome {
        username = resolvedUser;
        homeDirectory = resolvedHome;
      };
    };
}
