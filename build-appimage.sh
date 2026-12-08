#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
case "$(uname -m)" in
    x86_64) digest=ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0 ;;
    aarch64) digest=f0837e7448a0c1e4e650a93bb3e85802546e60654ef287576f46c71c126a9158 ;;
    *) printf 'Unsupported architecture: %s\n' "$(uname -m)" >&2; exit 1 ;;
esac

nixpkgs="nixpkgs=https://github.com/NixOS/nixpkgs/archive/dd3cfcafd3168dacca0c76edcb40f60247041ade.tar.gz"
package=$(nix-build -I "$nixpkgs" --no-out-link)
workspace=$(mktemp -d)
trap 'rm -rf -- "$workspace"' EXIT
tool="appimagetool-$(uname -m).AppImage"
curl --fail --location --silent --show-error --retry 3 \
    "https://github.com/AppImage/appimagetool/releases/download/1.9.1/$tool" \
    -o "$workspace/$tool"
printf '%s  %s\n' "$digest" "$workspace/$tool" | sha256sum --check -
chmod +x "$workspace/$tool"

GLIFF_BUILD_PACKAGE="$package" GLIFF_APPIMAGETOOL="$workspace/$tool" \
    nix-shell -I "$nixpkgs" --run 'python3 build.py --package "$GLIFF_BUILD_PACKAGE" --appimagetool "$GLIFF_APPIMAGETOOL"'
