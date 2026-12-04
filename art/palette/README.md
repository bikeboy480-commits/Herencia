# Master palette

The validator enforces the Herencia-48 master palette once `herencia-48.json` exists here. Until then it reports `Palette: not_configured` and skips color checks.

Format:

```json
{
  "format": "herencia.palette",
  "id": "herencia_48",
  "colors": ["#rrggbb", "... exactly 48 unique entries ..."],
  "applies_to": ["sprites", "tilesets"]
}
```

`applies_to` lists the asset categories (folders under `assets/`) that must use only palette colors. Fully transparent pixels are ignored. Color order is the canonical palette order; tools may export it to `.gpl` or `.ase` for art software.
