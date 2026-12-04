# Master palette

`herencia-48.json` is the approved Herencia-48 master palette (Art Studio Release 0.1). The validator enforces it by default and reports `Palette: enforced`. The camera clear color #191D27 is palette entry 1.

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
