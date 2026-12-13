# Art catalog (T-39)

Every in-game asset has an entry in herencia-content `art/catalog/*.json` before it ships. Since D-061 (R6, R8) the entry also records where the asset came from and what it cost, so a section's spend is summed from the catalog, never recalled.

Schema: `schemas/art-catalog.schema.json`. Check and spend report: `tools/art/catalog_check.py`.

## Entry fields

| Field | Required | What |
|---|---|---|
| `id`, `kind`, `area`, `status` | always | `id` is also the PixelLab library name, never a story name. Status: planned, draft, approved, in_game, superseded |
| `section` | for D-061 sections | Plan section the asset was made for (`vil.section.main_street`). Spend is summed per section |
| `used_generations` | shipped | Every generation spent on the asset, rejects included |
| `est_generations` | from the brief | The pre-generation brief's estimate (pipeline section 6) |
| `tool` | shipped | The PixelLab tool (`create_map_object`, `inpaint_image`, ...), or `script`, `hand` or `kit` (assembled from facade kit parts) |
| `pixellab_ids` | shipped, unless the tool is script, hand or kit | PixelLab job, character or object ids. The old name `pixellab_jobs` is still read (warning) |
| `references` | when used | Style, layout or init reference files |
| `gate` | shipped | Highest gate passed: 0 brief, 1 plan, 2 structure, 3 dressing, 4 in game |
| `source`, `sprite`, `note` | optional | Source PNG, in-game sprite id, short note. Other fields (size, anchor, canvas, frame_size, layout) are allowed |

Shipped means status `approved` or `in_game`. Generations that belong to no single entry (material samples, layout tests, rejected explorations) go in the file's `spend` list: `{"section", "gate", "generations", "tool", "date", "note"}`.

## Rules

| Code | Meaning |
|---|---|
| E_CATALOG_SCHEMA | Entry or spend line does not match the schema |
| E_CATALOG_DUPLICATE | Same id in two entries (any file) |
| E_CATALOG_PROVENANCE | Shipped entry without `used_generations`, `tool`, `pixellab_ids` or `gate`, in a file at version 0.2 or later or in an entry with a `section` |
| W_CATALOG_PROVENANCE | The same in an older entry (recorded before D-061): back-fill when the asset is next touched |
| W_CATALOG_BUDGET | `used_generations` more than twice `est_generations` (ART_STANDARDS section 6: ask Matt first) |
| W_CATALOG_LEGACY | File uses `pixellab_jobs` |
| W_CATALOG_SOURCE | With `--root`: the `source` file does not exist |

## Spend report

    python tools/art/catalog_check.py ../herencia-content/art/catalog --spend [--json]

One row per section (entries with no section are grouped as `<area> (no section)`): shipped and draft entries, estimate, generations used, spend log, total, and entries with no count. Planned entries add only to the estimate.
