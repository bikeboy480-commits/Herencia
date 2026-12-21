#!/usr/bin/env bash
# Builds the debug APK of the testing village (Pueblo de Pruebas) for phone tests.
# 1. assemble the build profile's packs into game/content (never sealed packs), validate
# 2. import, export with the "Android" preset (debug-signed)
# 3. verify the APK: no sealed pack, packs match the build manifest, content validates
# Needs tools/android/setup_cloud.sh (or Android export set up in the Godot editor) and the
# content repo checked out beside this one (../herencia-content) for the protagonist art.
# Usage: tools/android/build_apk.sh       (KEEP_CONTENT=1 keeps game/content afterwards)
#        PROFILE=android_art_review tools/android/build_apk.sh   (art review build, D-027:
#        adds the sealed art-only packs that profile names; APK name ends in -art-review)
#        PROFILE=android_village tools/android/build_apk.sh   (village grey-box: its own app,
#        dev.herencia.village, installs beside the test build; see docs/village-greybox.md)
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
GODOT="${GODOT:-$HOME/godot/godot}"
VERSION="$(sed -n 's/^config\/version="\(.*\)"/\1/p' "$REPO/game/project.godot")"
PROFILE="${PROFILE:-android_test}"
SUFFIX=""
[ "$PROFILE" = "android_test" ] || SUFFIX="-${PROFILE#android_}"
SUFFIX="${SUFFIX//_/-}"
OUT="$REPO/build/herencia-pueblo-de-pruebas-${VERSION}${SUFFIX}-debug.apk"
PRESET="Android"
if [ "$PROFILE" = "android_village" ]; then
  PRESET="Android Village"
  VVER="$(sed -n 's/^version\/name="\(.*\)"/\1/p' "$REPO/game/export_presets.cfg" | tail -1)"
  OUT="$REPO/build/herencia-village-${VVER}-debug.apk"
  # The game reports its version (menu, playtest flags) from config/version.village.
  GVER="$(sed -n 's/^config\/version.village="\(.*\)"/\1/p' "$REPO/game/project.godot")"
  [ "$GVER" = "$VVER" ] || { echo "game/project.godot config/version.village ($GVER) != preset version/name ($VVER)"; exit 1; }
fi
cd "$REPO"
mkdir -p "$REPO/build"
python3 tools/build_content.py --profile "$PROFILE"
"$GODOT" --headless --path game --import >/dev/null 2>&1
rm -f "$OUT" "$OUT.idsig" "$OUT.sha256"
"$GODOT" --headless --path game --export-debug "$PRESET" "$OUT" 2>&1 | grep -E "ERROR|WARNING" | grep -v "adb\|daemon" || true
test -s "$OUT" || { echo "export failed: no APK"; exit 1; }
python3 tools/verify_apk.py "$OUT" --profile "$PROFILE"
apksigner verify "$OUT" >/dev/null 2>&1 && echo "signature: ok (debug key)"
# Must be the pinned test key (tools/android/herencia-test.keystore, cert SHA-256 below), or
# the APK will not install over the previous build on Matt's phone.
PINNED="aa72bd4c7ccb554fec8a9baf1d89d7dbd9e7892a1cf89ec886bf08c3e181ab9b"
apksigner verify --print-certs "$OUT" 2>/dev/null | grep -q "SHA-256 digest: $PINNED" \
  || { echo "APK not signed with the pinned test key; run tools/android/setup_cloud.sh"; exit 1; }
echo "signing key: pinned test key"
sha256sum "$OUT" | cut -d' ' -f1 > "$OUT.sha256"
echo "APK: $OUT ($(du -h "$OUT" | cut -f1)), sha256 $(cat "$OUT.sha256")"
if [ "${KEEP_CONTENT:-0}" != "1" ]; then
  rm -r "$REPO/game/content"
fi
