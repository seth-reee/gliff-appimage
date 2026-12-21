# Gliff AppImage

Build a portable client for [Gliff](https://github.com/omacom/gliff), a
Hyprland remote desktop over SSH. The AppImage bundles the GTK client and its
runtime libraries. It uses your existing SSH configuration, Wayland session,
and graphics drivers. The remote desktop runs its own `gliff-server`.

## Download a build

Download the x86-64 AppImage and `SHA256SUMS` from the
[latest release](https://github.com/seth-reee/gliff-appimage/releases/latest).
Check the checksum and make the AppImage executable.
GitHub Actions also produces an [artifact](https://github.com/seth-reee/gliff-appimage/actions/workflows/appimage.yml)
on every push to `master`.

```sh
sha256sum -c SHA256SUMS
chmod +x Gliff-0.5.1-x86_64.AppImage
```

## Connect from Hyprland

Replace `username` and `remote-desktop.example` with your SSH username and
the remote hostname or SSH alias.

```sh
./Gliff-0.5.1-x86_64.AppImage --appimage-extract-and-run username@remote-desktop.example
```

Extract-and-run mode works without FUSE or a system-wide AppImage package.
The remote account needs an active Hyprland session and `gliff-server` on its
SSH command path. On Omarchy, use `omarchy pkg add gliff` if needed.

For Intel hardware decoding on NixOS, include `pkgs.intel-media-driver` in
`hardware.graphics.extraPackages`. Gliff uses Vulkan and VA-API for its GPU
pipeline. On Fedora with Intel graphics, RPM Fusion Nonfree's
`intel-media-driver` provides the VA-API H.264 decoder. Check for an H.264
profile with `VAEntrypointVLD` in `vainfo`. Add `--video cpu` to isolate a
graphics driver issue.

## Build locally

With Nix installed, run:

```sh
./build-appimage.sh
```

The script pins Nixpkgs and the Gliff release, verifies the official
`appimagetool` download, and checks that the finished image can print its
version. The result is written to `dist/`. The script builds for the current
architecture on x86-64 and AArch64. The live desktop connection has been
tested on x86-64 NixOS.

For an unpackaged test bundle, run:

```sh
nix-build
nix-shell --run 'python3 build.py --appdir-only'
./dist/Gliff.AppDir/AppRun --version
```

The package recipe follows the
[Nixarchy Gliff recipe](https://github.com/olafkfreund/nixarchy/blob/main/pkgs/gliff/default.nix).
The AppImage carries Gliff's upstream license and notice. The Nix recipe
and pinned Nixpkgs tree specify the sources used to build the client and
its bundled dependencies.
