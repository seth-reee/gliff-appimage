{ pkgs ? import <nixpkgs> {} }:
pkgs.mkShell {
  packages = with pkgs; [
    python3
    patchelf
    desktop-file-utils
    glib.dev
    adwaita-icon-theme
    hicolor-icon-theme
  ];

  GLIFF_ADWAITA_ICONS = "${pkgs.adwaita-icon-theme}/share/icons/Adwaita";
  GLIFF_HICOLOR_ICONS = "${pkgs.hicolor-icon-theme}/share/icons/hicolor";
  GLIFF_XKB_CONFIG = "${pkgs.xkeyboard-config}/etc/X11/xkb";
}
