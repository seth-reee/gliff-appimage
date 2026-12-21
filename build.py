#!/usr/bin/env python3
"""Bundle the Gliff Nix client as a relocatable AppDir and optionally an AppImage."""

import argparse
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile

PROJECT = Path(__file__).resolve().parent


def run(*args, capture=False):
    return subprocess.run(args, check=True, text=True, capture_output=capture).stdout


def stage(package, appdir):
    bin_dir = appdir / "usr/bin"
    lib_dir = appdir / "usr/lib"
    share = appdir / "usr/share"
    for directory in (bin_dir, lib_dir, share):
        directory.mkdir(parents=True)

    wrapper = package / "bin/gliff"
    client = package / "bin/.gliff-wrapped"
    metadata = wrapper.read_bytes()
    pixbuf = re.search(rb"/nix/store/[^\s\x00'\"]+/loaders\.cache", metadata)
    schemas = set(re.findall(rb"/nix/store/[^:\s\x00'\"]+/share/gsettings-schemas/[^:\s\x00'\"]+", metadata))
    gio = set(re.findall(rb"/nix/store/[^:\s\x00'\"]+/lib/gio/modules", metadata))
    if not client.is_file() or not pixbuf or not schemas:
        raise ValueError("Expected the GTK-wrapped client from the Gliff Nix package.")

    loader = Path(run("patchelf", "--print-interpreter", client, capture=True).strip())
    bundled = {}

    def copy_elf(source, target):
        source = source.resolve(strict=True)
        if target in bundled:
            if bundled[target] != source:
                raise ValueError(f"Conflicting libraries for {target.name}")
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        target.chmod(0o755)
        bundled[target] = source

    copy_elf(client, bin_dir / "gliff")
    for path in sorted(gio):
        for module in sorted(Path(os.fsdecode(path)).glob("*.so")):
            copy_elf(module, lib_dir / "gio-modules" / module.name)

    pixbuf_lines = []
    for line in Path(os.fsdecode(pixbuf[0])).read_text().splitlines():
        if line.startswith('"/nix/store/'):
            module = Path(line.strip('"'))
            copy_elf(module, lib_dir / "pixbuf-loaders" / module.name)
            line = f'"@GLIFF_APPDIR@/usr/lib/pixbuf-loaders/{module.name}"'
        if not line.startswith("#"):
            pixbuf_lines.append(line)
    gliff_data = share / "gliff"
    gliff_data.mkdir()
    (gliff_data / "pixbuf-loaders.cache").write_text("\n".join(pixbuf_lines) + "\n")

    for source in list(bundled.values()):
        for line in run(loader, "--list", source, capture=True).splitlines():
            if "=> not found" in line:
                raise ValueError(f"Unresolved dependency for {source.name}: {line.strip()}")
            match = re.match(r"\s*(?:(\S+)\s+=>\s+)?(/\S+)\s+\(", line)
            if match:
                name, dependency = match.groups()
                copy_elf(Path(dependency), lib_dir / Path(name or dependency).name)

    for target, source in bundled.items():
        if source == loader.resolve():
            continue
        for needed in run("patchelf", "--print-needed", target, capture=True).splitlines():
            if "/" in needed:
                run("patchelf", "--replace-needed", needed, Path(needed).name, target)
        relative_lib = os.path.relpath(lib_dir, target.parent)
        run("patchelf", "--set-rpath", f"$ORIGIN/{relative_lib}", target)

    # AppRun invokes the matching loader directly, which keeps the payload
    # independent of an interpreter installed at a fixed path on the host.
    shutil.copyfile(loader, lib_dir / "gliff-loader")
    (lib_dir / "gliff-loader").chmod(0o755)
    run("patchelf", "--set-interpreter", "/lib/" + loader.name, bin_dir / "gliff")
    resolved = run(lib_dir / "gliff-loader", "--library-path", lib_dir,
                   "--list", bin_dir / "gliff", capture=True)
    if "/nix/store/" in resolved:
        raise ValueError("The bundled client still resolves libraries from the Nix store.")

    shutil.copytree(package / "share", share, dirs_exist_ok=True)
    share.chmod(0o755)
    for directory in (share / "icons").rglob("*"):
        if directory.is_dir():
            directory.chmod(0o755)
    (share / "icons").chmod(0o755)
    schema_dir = share / "glib-2.0/schemas"
    schema_dir.mkdir(parents=True)
    for path in sorted(schemas):
        for schema in sorted((Path(os.fsdecode(path)) / "glib-2.0/schemas").glob("*.xml")):
            shutil.copyfile(schema, schema_dir / schema.name)
    run("glib-compile-schemas", "--strict", schema_dir)
    for theme in ("Adwaita", "hicolor"):
        variable = f"GLIFF_{theme.upper()}_ICONS"
        if variable not in os.environ:
            raise ValueError(f"Set {variable} or run the builder in nix-shell.")
        shutil.copytree(os.environ[variable], share / "icons" / theme, dirs_exist_ok=True)

    xkb_config = os.environ.get("GLIFF_XKB_CONFIG")
    if not xkb_config or not (Path(xkb_config) / "rules/evdev").is_file():
        raise ValueError("Set GLIFF_XKB_CONFIG to the XKB data directory or run the builder in nix-shell.")
    shutil.copytree(xkb_config, share / "X11/xkb")

    shutil.copy2(PROJECT / "AppRun", appdir / "AppRun")
    (appdir / "gliff.desktop").symlink_to("usr/share/applications/gliff.desktop")
    (appdir / "gliff.svg").symlink_to("usr/share/icons/hicolor/scalable/apps/gliff.svg")
    (appdir / ".DirIcon").symlink_to("gliff.svg")
    run("desktop-file-validate", appdir / "gliff.desktop")
    version = run(appdir / "AppRun", "--version", capture=True).strip()
    match = re.fullmatch(r"gliff ([0-9]+\.[0-9]+\.[0-9]+)", version)
    if not match:
        raise ValueError(f"Unexpected Gliff version output: {version}")
    return match[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, default=PROJECT / "result")
    parser.add_argument("--output", type=Path, default=PROJECT / "dist")
    parser.add_argument("--appdir-only", action="store_true")
    parser.add_argument("--appimagetool", default="appimagetool")
    args = parser.parse_args()

    args.output.mkdir(parents=True, exist_ok=True)
    try:
        if not args.appdir_only and not shutil.which(args.appimagetool):
            raise ValueError("Provide the official tool with --appimagetool, or use --appdir-only.")
        with tempfile.TemporaryDirectory(prefix=".gliff-", dir=args.output) as workspace:
            appdir = Path(workspace).resolve() / "Gliff.AppDir"
            version = stage(args.package.resolve(strict=True), appdir)
            if args.appdir_only:
                destination = args.output / appdir.name
                appdir.rename(destination)
            else:
                filename = f"Gliff-{version}-{platform.machine()}.AppImage"
                image = appdir.parent / filename
                env = dict(os.environ, APPIMAGE_EXTRACT_AND_RUN="1")
                subprocess.run([args.appimagetool, appdir, image], check=True, env=env)
                with image.open("rb") as image_file:
                    header = image_file.read(11)
                if not header.startswith(b"\x7fELF") or header[8:11] != b"AI\x02":
                    raise ValueError("appimagetool did not produce a type 2 AppImage.")
                image_version = subprocess.run(
                    [image, "--version"], check=True, text=True,
                    stdout=subprocess.PIPE, env=env,
                ).stdout.strip()
                # NixOS appimage-run may print an installation message before the version.
                if image_version.splitlines()[-1:] != [f"gliff {version}"]:
                    raise ValueError(f"The generated AppImage failed its version check: {image_version!r}")
                destination = args.output / filename
                image.replace(destination)
            print(destination)
    except (IndexError, OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Build failed: {error}\n")


if __name__ == "__main__":
    main()
