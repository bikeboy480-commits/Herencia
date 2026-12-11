# tools/

Standalone tooling that runs without Godot.

- `validate.py`: content validator entry point. See [docs/validator.md](../docs/validator.md).
- `reachability.py`: stage checkpoint reachability (D-043): per declared story state, are the listed targets and the safe return point reachable. IDs and codes only, sealed IDs hashed. See spec section 7.12.
- `feasibility.py`: content counts per category against a target budget, counts only. See [docs/feasibility.md](../docs/feasibility.md).
- `validator/herencia_validator/`: validator package (Python 3.11+, `jsonschema`, `Pillow`).
- `godot/capture_scenes.gd`: 1x captures of objects, authored tiles and the readable view on the test fixture map.
- `art/terrain_template.py`: writes a corner16 autotile guide image. See [docs/art-asset-contract.md](../docs/art-asset-contract.md).
- `audio/generate_placeholders.py`: synthesizes the placeholder music and SFX in `game/assets/audio/placeholder/` (needs numpy and ffmpeg). See [docs/sound-direction.md](../docs/sound-direction.md).

## Building the phone app on Windows

In Git Bash, with Android Studio and Godot's export templates installed:

```
export GODOT=/path/to/Godot_console.exe PYTHON=.venv/Scripts/python.exe
export JAVA_HOME="C:/Program Files/Android/Android Studio/jbr"
export APKSIGNER="$LOCALAPPDATA/Android/Sdk/build-tools/36.0.0/apksigner.bat"
export GODOT_ANDROID_KEYSTORE_DEBUG_PATH="$(pwd -W)/tools/android/herencia-test.keystore"
PROFILE=android_benchmark bash tools/android/build_apk.sh
```

`tools/android/Install-Benchmark.bat` installs the newest benchmark APK beside it or in Downloads.
