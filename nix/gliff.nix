{
  lib,
  rustPlatform,
  src,
  pkg-config,
  nasm,
  patchelf,
  wrapGAppsHook4,
  gtk4,
  libadwaita,
  dbus,
  libdrm,
  libgbm,
  libva,
  libxkbcommon,
  wayland,
  vulkan-loader,
  openssh,
}:

rustPlatform.buildRustPackage {
  pname = "gliff";
  version = (lib.importTOML "${src}/Cargo.toml").workspace.package.version;
  inherit src;
  cargoLock.lockFile = "${src}/Cargo.lock";

  nativeBuildInputs = [ pkg-config nasm patchelf wrapGAppsHook4 ];
  buildInputs = [ gtk4 libadwaita dbus libdrm libgbm libva libxkbcommon wayland ];

  postInstall = ''
    install -Dm644 pkgbuild/gliff.desktop -t "$out/share/applications"
    install -Dm644 pkgbuild/gliff.svg -t "$out/share/icons/hicolor/scalable/apps"
    install -Dm644 LICENSE NOTICE -t "$out/share/licenses/gliff"
  '';

  # Only the GTK client needs the application wrapper and SSH on PATH.
  dontWrapGApps = true;
  postFixup = ''
    for program in gliff gliff-server gliff-probe; do
      # The Vulkan loader is opened at runtime by ash.
      patchelf --add-rpath "${lib.makeLibraryPath [ vulkan-loader ]}" "$out/bin/$program"
    done
    wrapGApp "$out/bin/gliff" --prefix PATH : "${lib.makeBinPath [ openssh ]}"
  '';

  meta = {
    description = "Hyprland remote desktop over SSH";
    homepage = "https://github.com/omacom/gliff";
    license = with lib.licenses; [ mit bsd2 ];
    mainProgram = "gliff";
    platforms = [ "x86_64-linux" "aarch64-linux" ];
  };
}
