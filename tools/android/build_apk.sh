#!/usr/bin/env bash
# Builds the debug APK of the testing village (Pueblo de Pruebas) for phone tests.
# 1. assemble the build profile's packs into game/content (never sealed packs), validate
# 2. import, export with the "Android" preset (debug-signed)
# 3. verify the APK: no sealed pack, packs match the build manifest, content validates
# Needs tools/android/setup_cloud.sh (or Android export set up in the Godot editor) and the
# content repo checked out beside this one (../herencia-content) for the protagonist art.
# Usage: tools/android/build_apk.sh       (KEEP_CONTENT=1 keeps game/content afterwards)
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
GODOT="${GODOT:-$HOME/godot/godot}"
VERSION="$(sed -n 's/^config\/version="\(.*\)"/\1/p' "$REPO/game/project.godot")"
OUT="$REPO/build/herencia-pueblo-de-pruebas-${VERSION}-debug.apk"
cd "$REPO"
mkdir -p "$REPO/build"
python3 tools/build_content.py --profile android_test
"$GODOT" --headless --path game --import >/dev/null 2>&1
rm -f "$OUT" "$OUT.idsig" "$OUT.sha256"
"$GODOT" --headless --path game --export-debug Android "$OUT" 2>&1 | grep -E "ERROR|WARNING" | grep -v "adb\|daemon" || true
test -s "$OUT" || { echo "export failed: no APK"; exit 1; }
python3 tools/verify_apk.py "$OUT"
apksigner verify "$OUT" >/dev/null 2>&1 && echo "signature: ok (debug key)"
sha256sum "$OUT" | cut -d' ' -f1 > "$OUT.sha256"
echo "APK: $OUT ($(du -h "$OUT" | cut -f1)), sha256 $(cat "$OUT.sha256")"
if [ "${KEEP_CONTENT:-0}" != "1" ]; then
  rm -r "$REPO/game/content"
fi
