# Save file vectors

Shared by the Godot tests (`game/tests/test_save_system.gd`) and pytest (`tests/validator/test_save_schema.py`).

- `migration_v1.json`: a format 1 save against Pueblo de Pruebas 0.3.0. The Godot test adds `migrations` to the loaded pack (renamed `pdp.flag.old_met` to `pdp.flag.met_vendor` and `pdp.dlg.old_dialogue` to `pdp.dlg.guia`, retired `pdp.flag.gone`) and checks the result, including the `learner` and `field_guide` sections (`pdp.frm.greet_gone` and `pdp.fg.gone` are undefined and dropped). `pdp.flag.removed` is undefined and dropped; `zzz.*` IDs and the `zzz_future_system` section belong to packs and systems that are not loaded and are kept.
- `legacy_v0.json`: a bare `GameState.to_dict()` snapshot (format 0), upgraded on load.
