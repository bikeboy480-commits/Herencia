#!/usr/bin/env bash
# One-time setup for exporting Android APKs on a Linux machine without Android Studio
# (for example a cloud sandbox). Installs Godot 4.7.2, its Android export templates,
# apksigner/zipalign/adb from Ubuntu packages, and points Godot's editor settings at a
# minimal SDK folder. Godot's non-Gradle export needs only these tools plus a debug
# keystore, which Godot generates on first run.
# Usage: tools/android/setup_cloud.sh
set -euo pipefail
GODOT_VERSION="${GODOT_VERSION:-4.7.2}"
GODOT_DIR="${GODOT_DIR:-$HOME/godot}"
SDK_DIR="${ANDROID_SDK_DIR:-$HOME/android-sdk}"
TEMPLATES="$HOME/.local/share/godot/export_templates/${GODOT_VERSION}.stable"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"

if [ ! -x "$GODOT_DIR/godot" ]; then
  mkdir -p "$GODOT_DIR"
  curl -sSL -o "$GODOT_DIR/g.zip" "https://github.com/godotengine/godot/releases/download/${GODOT_VERSION}-stable/Godot_v${GODOT_VERSION}-stable_linux.x86_64.zip"
  unzip -qo "$GODOT_DIR/g.zip" -d "$GODOT_DIR"
  mv "$GODOT_DIR"/Godot_v*_linux.x86_64 "$GODOT_DIR/godot"
  rm -f "$GODOT_DIR/g.zip"
fi
if [ ! -f "$TEMPLATES/android_debug.apk" ]; then
  mkdir -p "$TEMPLATES"
  TPZ="$TEMPLATES/templates.tpz"
  curl -sSL -o "$TPZ" "https://github.com/godotengine/godot/releases/download/${GODOT_VERSION}-stable/Godot_v${GODOT_VERSION}-stable_export_templates.tpz"
  unzip -qjo "$TPZ" 'templates/android_debug.apk' 'templates/android_release.apk' 'templates/version.txt' -d "$TEMPLATES"
  rm -f "$TPZ"
fi
if ! command -v apksigner >/dev/null; then
  sudo DEBIAN_FRONTEND=noninteractive apt-get update -q
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -q apksigner zipalign adb
fi
mkdir -p "$SDK_DIR/platform-tools" "$SDK_DIR/build-tools/34.0.0"
ln -sf "$(command -v adb)" "$SDK_DIR/platform-tools/adb"
ln -sf "$(command -v apksigner)" "$SDK_DIR/build-tools/34.0.0/apksigner"
ln -sf "$(command -v zipalign)" "$SDK_DIR/build-tools/34.0.0/zipalign"

# The first editor run writes editor settings and the debug keystore.
"$GODOT_DIR/godot" --headless --path "$REPO/game" --import >/dev/null 2>&1 || true
SETTINGS="$(ls "$HOME"/.config/godot/editor_settings-4*.tres | head -1)"
if grep -q '^export/android/android_sdk_path' "$SETTINGS"; then
  sed -i "s#^export/android/android_sdk_path = .*#export/android/android_sdk_path = \"$SDK_DIR\"#" "$SETTINGS"
else
  echo "export/android/android_sdk_path = \"$SDK_DIR\"" >> "$SETTINGS"
fi
# Pinned test key: every build is signed with tools/android/herencia-test.keystore so a new
# APK installs over the previous one (a fresh debug key per machine would block updates).
KS="$REPO/tools/android/herencia-test.keystore"
for kv in "debug_keystore = \"$KS\"" 'debug_keystore_user = "androiddebugkey"' 'debug_keystore_pass = "android"'; do
  key="${kv%% =*}"
  sed -i "/^export\/android\/$key = /d" "$SETTINGS"
  echo "export/android/$kv" >> "$SETTINGS"
done
echo "Android export ready: Godot $GODOT_VERSION, SDK tools in $SDK_DIR"
