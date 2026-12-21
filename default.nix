{ pkgs ? import <nixpkgs> { } }:

pkgs.callPackage ./nix/gliff.nix {
  src = builtins.fetchTarball {
    url = "https://github.com/omacom/gliff/archive/refs/tags/v0.5.1.tar.gz";
    sha256 = "042h7kbidmj5p265dml2cywcxkqy32kvldc73zyis1valgr5d04g";
  };
}
