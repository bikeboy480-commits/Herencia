# Production feasibility report

`tools/feasibility.py` counts content per category across packs and compares the counts with a target budget, so a scope proposal can be checked in counts only (T-17, D-031). It prints category names and numbers, never IDs, names or text, so sealed packs are safe to count.

```
python tools/feasibility.py                              # counts in ./content and ../herencia-content/content
python tools/feasibility.py --budget scope.json          # against a budget
python tools/feasibility.py --budget scope.json --json   # machine-readable
python tools/feasibility.py path/to/content              # other roots
```

## Columns

| Column | Meaning |
|---|---|
| authored | Defined content. World catalog entries count here once their `status` is `draft` or `approved`; curriculum inventory rows once `authored` |
| planned | World catalog entries with `status: planned` (or none) and curriculum inventory rows with `status: planned` |
| target | Budget number for the category |
| authored% | authored / target |
| gap | target minus (authored + planned). Negative means the plan is over budget |
| status | `short`, `covered` or `over`, comparing authored + planned with the target |

The report runs the validator first and shows its error count; fix errors before trusting counts.

## Categories

Every validator ID type, by its report label: `maps`, `characters`, `dialogues`, `encounters`, `quests`, `guide_entries`, `lexical_units`, `intents`, `formulations`, `sprites`, `tilesets`, `regions`, `locations`, `inhabitants`, `specimens`, `discoveries`, `curriculum_stages`, `competencies`, and others. Breakdowns:

| Category | Counts |
|---|---|
| `regions.waking`, `regions.dream` | Regions per realm |
| `specimens.<category>` | `creature`, `wildlife`, `flora`, `fungi`, `other` |
| `specimens.<realm>` | `waking`, `dream`, `both` |
| `inhabitants.recurring` | Inhabitants marked `recurring` |
| `discoveries.<type>` | `view`, `lore`, `specimen`, `item`, `shortcut`, `other` |
| `inventory.units`, `inventory.intents` | Curriculum inventory rows per type |
| `inventory.core`, `inventory.familiar`, `inventory.receptive` | Curriculum inventory rows per tier |

A budget may name any category, including ones with no content yet (they report 0).

## Budget format

```json
{
  "format": "herencia.budget",
  "targets": {
    "regions.waking": 10,
    "regions.dream": 5,
    "maps": 30,
    "specimens": 40,
    "inhabitants.recurring": 12,
    "inventory.intents": 300
  }
}
```

Numbers above are an example of the format only. Real targets come from Headquarters' integrated scope proposal and Matt's approval.
