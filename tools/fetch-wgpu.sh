#!/bin/sh
# Downloads the pinned wgpu-native release for this system into lib/bloodscene/vendor.
# Run it once before the first build. On Windows, run it from Git Bash.
set -eu
version=v29.0.1.1
case "$(uname -s)-$(uname -m)" in
    Darwin-arm64) name=wgpu-macos-aarch64-release
        want=a5797a37b1adf720bcd5dcffb291edbbd5b7b14be0a3874c28e6393a655a7a3e ;;
    MINGW*-x86_64|MSYS*-x86_64) name=wgpu-windows-x86_64-msvc-release
        want=7e67d7445c42aeb85e30f88930fd8d7d83ee769e3390aeb1ada75ebf3cf78132 ;;
    *) echo "fetch-wgpu: no pinned build for $(uname -s) $(uname -m)" >&2; exit 1 ;;
esac
vendor=$(cd "$(dirname "$0")/.." && pwd)/lib/bloodscene/vendor
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
curl -fsSL -o "$work/wgpu.zip" "https://github.com/gfx-rs/wgpu-native/releases/download/$version/$name.zip"
got=$( (sha256sum "$work/wgpu.zip" 2>/dev/null || shasum -a 256 "$work/wgpu.zip") | cut -d' ' -f1)
[ "$got" = "$want" ] || { echo "fetch-wgpu: wrong digest $got" >&2; exit 1; }
mkdir "$work/files"
# bsdtar reads zip files and comes with both systems. Git Bash has its own tar, which does not.
tar=/usr/bin/tar
[ "$name" = wgpu-macos-aarch64-release ] || tar=/c/Windows/System32/tar.exe
(cd "$work/files" && "$tar" -xf ../wgpu.zip)
rm -rf "$vendor"
mkdir -p "$vendor/lib"
cp -R "$work/files/include" "$vendor/include"
if [ "$name" = wgpu-macos-aarch64-release ]; then
    # Only the static library, so the linker cannot choose the dylib and programs stay one file.
    cp "$work/files/lib/libwgpu_native.a" "$vendor/lib/"
else
    # The import library, under the name the linker looks for, and the DLL that goes beside the .exe.
    cp "$work/files/lib/wgpu_native.dll.lib" "$vendor/lib/wgpu_native.lib"
    cp "$work/files/lib/wgpu_native.dll" "$vendor/lib/"
fi
echo "wgpu-native $version is in $vendor"
