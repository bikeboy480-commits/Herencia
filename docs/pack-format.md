# Content pack format

Technical reference for the pack layout and manifest. This is not the Content Authoring Specification, which follows once the schemas, validator and sample pack are tested.

## Layout

```
content/<pack_id>/
  manifest.json          required
  state/*.json           flags and counters
  characters/*.json      speakers and participants
  dialogue/*.json
  encounters/*.json
  lexicon/*.json         lexical units, intents, formulations, minimal pairs
  field_guide/*.json
  quests/*.json
  match_tests/*.json     deterministic intent-matching cases
  sprites/*.json         sprite sheet definitions
  tilesets/*.json        tile atlas definitions
  strings/<locale>.json  es-MX required, en optional
  assets/<category>/     images and audio referenced by content (see docs/art-asset-contract.md)
```

Every JSON document outside `manifest.json` declares its `kind` and `schema_version`. The folder must match the kind. A pack may omit folders it does not use.

## Manifest

Schema: `schemas/pack-manifest.schema.json`.

| Field | Required | Notes |
|---|---|---|
| `format` | yes | Always `herencia.pack` |
| `id` | yes | Equals the folder name |
| `namespace` | yes | First segment of every ID the pack defines; unique across packs |
| `version` | yes | Pack version, `MAJOR.MINOR.PATCH` |
| `schema_version` | yes | Schema set targeted, `MAJOR.MINOR` (currently `0.1`) |
| `classification` | yes | `canonical`, `noncanonical` or `test_only` |
| `visibility` | yes | `public` or `sealed`. Only canonical packs may be sealed. Sealed redacts IDs and paths in validator reports |
| `dependencies` | no | `[{ "id": "...", "version": ">=0.1.0 <0.2.0" }]` |
| `migrations` | no | `renamed` (old ID to new ID) and `retired` (list of IDs) |
| `tags` | no | Free-form, for tooling only |

Example (placeholder values):

```json
{
  "format": "herencia.pack",
  "id": "sample_pack",
  "namespace": "smp",
  "version": "0.1.0",
  "schema_version": "0.1",
  "classification": "test_only",
  "visibility": "public",
  "dependencies": []
}
```

## Rules

- IDs are `<namespace>.<type>.<name>`, lowercase, digits and underscores, dot separated.
- A pack may only reference IDs from itself or its declared dependencies.
- Canonical packs may not depend on noncanonical or test_only packs.
- Save namespace follows classification: canonical and noncanonical saves never mix. Test_only packs never load in player or sandbox builds.
- Renamed and retired IDs may not be redefined or referenced.
- Saves store content IDs plus pack versions; migrations map old IDs forward.
