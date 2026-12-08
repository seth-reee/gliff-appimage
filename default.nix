{ pkgs ? import <nixpkgs> { } }:

pkgs.callPackage ./nix/gliff.nix {
  src = builtins.fetchTarball {
    url = "https://github.com/omacom/gliff/archive/refs/tags/v0.4.3.tar.gz";
    sha256 = "1czjvmdvd63igcwcdl3jsf024azs53k3laaxx4wpmxv2f1hry0yi";
  };
}
