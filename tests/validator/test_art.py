"""Art asset contract checks (docs/art-asset-contract.md). Each test breaks one rule."""
import json
import zlib
import struct

from PIL import Image, ImageDraw

from herencia_validator.semantic import Validator
from conftest import FIXTURES, ROOT

SPR = "sprites/sprites.json"
TS = "tilesets/tilesets.json"
SHEET = "assets/sprites/characters/chr_a.png"
ATLAS = "assets/tilesets/tst_village.png"
PALETTE = FIXTURES.parent / "palette" / "test-48.json"


def sprite(d):
    return d["sprites"][0]


def tileset(d):
    return d["tilesets"][0]


def load_img(ws, rel):
    with Image.open(ws.root / "tst_core" / rel) as im:
        return im.convert("RGBA")


def save_img(ws, rel, img):
    path = ws.root / "tst_core" / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def codes_with_palette(ws, palette=PALETTE):
    return sorted({i.code for i in Validator(ROOT / "schemas", palette).run([ws.root]).issues})


# ---------------------------------------------------------------- fixture
def test_fixture_clean_with_palette(ws):
    result = Validator(ROOT / "schemas", PALETTE).run([ws.root])
    assert [(i.code, i.file, i.pointer) for i in result.issues] == []
    assert result.palette == "enforced"
    assert result.stats["tst_core"]["assets"] == {"images": 4, "audio": 0}
    assert result.stats["tst_core"]["counts"]["sprites"] == 1
    assert result.stats["tst_core"]["counts"]["tilesets"] == 1


def test_palette_absent_is_not_configured(ws, tmp_path):
    result = Validator(ROOT / "schemas", tmp_path / "none.json").run([ws.root])
    assert result.palette == "not_configured" and not result.issues


# ---------------------------------------------------------------- naming and format
def test_asset_path_convention(ws):
    save_img(ws, "assets/sprites/characters/Bad-Name.png", Image.new("RGBA", (48, 64)))
    assert "E_ASSET_PATH" in ws.codes()


def test_asset_unknown_category(ws):
    save_img(ws, "assets/misc/thing.png", Image.new("RGBA", (8, 8), (1, 1, 1, 255)))
    assert "E_ASSET_PATH" in ws.codes()


def test_schema_rejects_old_flat_asset_path(ws):
    ws.edit("characters/characters.json", lambda d: d["characters"][1].update(portrait="assets/chr_b.png"))
    assert "E_SCHEMA" in ws.codes()


def test_source_files_not_allowed_in_packs(ws):
    ws.write("assets/sprites/characters/chr_a.aseprite", "x")
    assert "E_ASSET_PATH" in ws.codes()


def test_unused_asset_warns(ws):
    save_img(ws, "assets/portraits/extra.png", Image.new("RGBA", (32, 32), (32, 32, 64, 255)))
    assert "W_ASSET_UNUSED" in ws.codes()


def test_not_a_png(ws):
    ws.write("assets/portraits/chr_b.png", "not an image")
    assert "E_IMAGE_FORMAT" in ws.codes()


def _png(width, height, depth, ctype):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    ihdr = struct.pack(">IIBBBBB", width, height, depth, ctype, 0, 0, 0)
    bpp = {(16, 6): 8, (8, 2): 3}[(depth, ctype)]
    raw = b"".join(b"\0" + b"\0" * (width * bpp) for _ in range(height))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def test_sixteen_bit_png_rejected(ws):
    (ws.root / "tst_core" / "assets/portraits/chr_b.png").write_bytes(_png(4, 4, 16, 6))
    assert "E_IMAGE_FORMAT" in ws.codes()


def test_rgb_without_alpha_rejected(ws):
    (ws.root / "tst_core" / "assets/portraits/chr_b.png").write_bytes(_png(4, 4, 8, 2))
    assert "E_IMAGE_FORMAT" in ws.codes()


def test_indexed_png_accepted(ws):
    img = load_img(ws, "assets/portraits/chr_b.png").convert("P")
    save_img(ws, "assets/portraits/chr_b.png", img)
    assert ws.codes() == []


def test_image_too_large(ws):
    save_img(ws, "assets/guide/fg_a_0.png", Image.new("RGBA", (2049, 8), (1, 1, 1, 255)))
    assert "E_IMAGE_SIZE" in ws.codes()


def test_partial_alpha_in_sprite(ws):
    img = load_img(ws, SHEET)
    img.putpixel((20, 30), (10, 10, 10, 128))
    save_img(ws, SHEET, img)
    assert "E_IMAGE_ALPHA" in ws.codes()


def test_partial_alpha_allowed_in_ui(ws):
    save_img(ws, "assets/guide/fg_a_0.png", Image.new("RGBA", (16, 16), (10, 10, 10, 128)))
    assert "E_IMAGE_ALPHA" not in ws.codes()


def test_off_palette_color(ws):
    img = load_img(ws, SHEET)
    img.putpixel((20, 30), (1, 2, 3, 255))
    save_img(ws, SHEET, img)
    assert "E_IMAGE_PALETTE" in codes_with_palette(ws)
    assert "E_IMAGE_PALETTE" not in ws.codes()  # no palette configured


def test_palette_scope_excludes_guide(ws):
    save_img(ws, "assets/guide/fg_a_0.png", Image.new("RGBA", (16, 16), (1, 2, 3, 255)))
    assert "E_IMAGE_PALETTE" not in codes_with_palette(ws)


def test_invalid_palette_file(ws, tmp_path):
    bad = tmp_path / "p.json"
    bad.write_text(json.dumps({"format": "herencia.palette", "colors": ["#000000"] * 48}))
    assert "E_PALETTE" in codes_with_palette(ws, bad)


# ---------------------------------------------------------------- sprites
def test_character_frame_size_contract(ws):
    ws.edit(SPR, lambda d: sprite(d).update(frame_size=[32, 64]))
    assert "E_SPRITE_CONTRACT" in ws.codes()


def test_character_anchor_contract(ws):
    ws.edit(SPR, lambda d: sprite(d).update(anchor=[24, 64]))
    assert "E_SPRITE_CONTRACT" in ws.codes()


def test_character_needs_walk(ws):
    ws.edit(SPR, lambda d: sprite(d)["animations"].pop("walk"))
    assert "E_SPRITE_CONTRACT" in ws.codes()


def test_character_needs_four_directions(ws):
    ws.edit(SPR, lambda d: sprite(d)["animations"]["walk"]["rows"].pop("up"))
    assert "E_SPRITE_CONTRACT" in ws.codes()


def test_mirror_counts_as_direction(ws):
    def edit(d):
        for a in sprite(d)["animations"].values():
            a["rows"].pop("left")
            a["mirror"] = {"left": "right"}
    ws.edit(SPR, edit)
    assert ws.codes() == []


def test_diagonals_all_four_ok(ws):
    def edit(d):
        for a in sprite(d)["animations"].values():
            a["rows"].update(down_left=1, down_right=2, up_left=1)
            a["mirror"] = {"up_right": "up_left"}
    ws.edit(SPR, edit)
    assert ws.codes() == []


def test_diagonals_partial_rejected(ws):
    ws.edit(SPR, lambda d: sprite(d)["animations"]["walk"]["rows"].update(down_left=1, down_right=2))
    assert "E_SPRITE_CONTRACT" in ws.codes()


def test_mirror_of_missing_row(ws):
    def edit(d):
        walk = sprite(d)["animations"]["walk"]
        walk["rows"].pop("left")
        walk["rows"].pop("right")
        walk["mirror"] = {"left": "right"}
    ws.edit(SPR, edit)
    assert "E_SPRITE_CONTRACT" in ws.codes()


def test_row_and_rows_exclusive(ws):
    ws.edit(SPR, lambda d: sprite(d)["animations"]["walk"].update(row=0))
    assert "E_SCHEMA" in ws.codes()


def test_sprite_image_folder_matches_class(ws):
    ws.edit(SPR, lambda d: sprite(d).update({"class": "prop"}))
    assert "E_ASSET_PATH" in ws.codes()


def test_footprint_outside_frame(ws):
    ws.edit(SPR, lambda d: sprite(d).update(footprint={"x": -30, "y": -10, "w": 20, "h": 10}))
    assert "E_SPRITE_FOOTPRINT" in ws.codes()


def test_sheet_size_not_whole_frames(ws):
    save_img(ws, SHEET, load_img(ws, SHEET).crop((0, 0, 140, 256)))
    assert "E_SPRITE_SHEET_SIZE" in ws.codes()


def test_frame_out_of_range(ws):
    ws.edit(SPR, lambda d: sprite(d)["animations"]["walk"].update(sequence=[1, 0, 3, 0]))
    assert "E_SPRITE_FRAME_RANGE" in ws.codes()


def test_row_out_of_range(ws):
    ws.edit(SPR, lambda d: sprite(d)["animations"]["walk"]["rows"].update(up=4))
    assert "E_SPRITE_FRAME_RANGE" in ws.codes()


def test_empty_frame(ws):
    img = load_img(ws, SHEET)
    ImageDraw.Draw(img).rectangle([96, 64, 143, 127], fill=(0, 0, 0, 0))
    save_img(ws, SHEET, img)
    assert "E_SPRITE_EMPTY_FRAME" in ws.codes()


def test_idle_baseline(ws):
    img = load_img(ws, SHEET)
    img.paste(img.crop((0, 0, 48, 63)), (0, 1))  # shift idle-down one pixel lower
    save_img(ws, SHEET, img)
    issues = [i for i in ws.run().issues if i.code == "W_SPRITE_BASELINE"]
    assert issues and issues[0].args["got"] == 60 and issues[0].args["want"] == 59


def test_visible_height(ws):
    img = load_img(ws, SHEET)
    ImageDraw.Draw(img).rectangle([16, 4, 31, 13], fill=img.getpixel((20, 20)))  # head now starts at row 4
    save_img(ws, SHEET, img)
    issues = [i for i in ws.run().issues if i.code == "W_SPRITE_HEIGHT"]
    assert issues and issues[0].args["got"] == 56


def test_character_sprite_reference_type(ws):
    ws.edit("characters/characters.json", lambda d: d["characters"][0].update(sprite="tst.ts.village"))
    assert "E_REF_TYPE" in ws.codes()


# ---------------------------------------------------------------- tilesets
def test_tile_size_is_32(ws):
    ws.edit(TS, lambda d: tileset(d).update(tile_size=16))
    assert "E_SCHEMA" in ws.codes()


def test_atlas_grid(ws):
    save_img(ws, ATLAS, load_img(ws, ATLAS).crop((0, 0, 250, 128)))
    assert "E_TILESET_GRID" in ws.codes()


def test_block_out_of_bounds(ws):
    ws.edit(TS, lambda d: tileset(d)["blocks"][0].update(origin=[6, 0]))
    assert "E_TILESET_BOUNDS" in ws.codes()


def test_regions_overlap(ws):
    ws.edit(TS, lambda d: tileset(d)["tiles"][0].update(origin=[3, 0]))
    assert "E_TILESET_OVERLAP" in ws.codes()


def test_animation_frames_overlap_next_tile(ws):
    ws.edit(TS, lambda d: tileset(d)["tiles"][1]["animation"].update(frames=3))
    assert "E_TILESET_OVERLAP" in ws.codes()


def test_undeclared_terrain(ws):
    ws.edit(TS, lambda d: tileset(d)["blocks"][0].update(upper="sand"))
    assert "E_LOCAL_MISSING" in ws.codes()


def test_block_terrains_differ(ws):
    ws.edit(TS, lambda d: tileset(d)["blocks"][0].update(upper="grass"))
    assert "E_TILESET_TERRAIN" in ws.codes()


def test_terrain_variant_must_be_ground(ws):
    ws.edit(TS, lambda d: tileset(d)["tiles"][2].update(layer="objects"))
    assert "E_TILESET_TERRAIN" in ws.codes()


def test_duplicate_local_id(ws):
    ws.edit(TS, lambda d: tileset(d)["tiles"][0].update(id="dirt_on_grass"))
    assert "E_LOCAL_DUPLICATE" in ws.codes()


def test_empty_tile(ws):
    img = load_img(ws, ATLAS)
    ImageDraw.Draw(img).rectangle([96, 96, 127, 127], fill=(0, 0, 0, 0))
    save_img(ws, ATLAS, img)
    assert "E_TILE_EMPTY" in ws.codes()


def test_ground_tile_must_be_opaque(ws):
    img = load_img(ws, ATLAS)
    img.putpixel((5, 5), (0, 0, 0, 0))
    save_img(ws, ATLAS, img)
    assert "E_TILE_NOT_OPAQUE" in ws.codes()


def test_object_tile_may_have_transparency(ws):
    # The fixture tree already has transparent pixels around the canopy.
    assert "E_TILE_NOT_OPAQUE" not in ws.codes()


def test_collision_outside_tile(ws):
    ws.edit(TS, lambda d: tileset(d)["tiles"][0]["collision"][0].update(y=60))
    assert "E_TILE_COLLISION" in ws.codes()


def test_sealed_pack_art_issues_are_redacted(ws):
    from herencia_validator import report
    ws.edit("manifest.json", lambda m: m.update(classification="canonical", visibility="sealed"))
    save_img(ws, "assets/portraits/zqxsecretname.png", Image.new("RGBA", (8, 8), (9, 9, 9, 128)))
    ws.edit(TS, lambda d: tileset(d)["tiles"][0].update(id="zqxsecrettile", origin=[3, 0]))
    result = ws.run()
    assert {"W_ASSET_UNUSED", "E_TILESET_OVERLAP"} <= {i.code for i in result.issues}
    text = report.to_text(result, True) + report.to_json(result, True)
    assert "zqxsecret" not in text


def test_repo_master_palette_is_valid():
    from herencia_validator.art import load_palette
    colors, scope = load_palette(ROOT / "art" / "palette" / "herencia-48.json")
    assert len(colors) == 48 and set(scope) == {"sprites", "tilesets"}
    assert (0x19, 0x1D, 0x27) in colors  # camera clear color (game/project.godot)


def _extra(tmp_path, colors, scope=("sprites",), name="extra.json"):
    p = tmp_path / name
    p.write_text(json.dumps({"format": "herencia.palette", "id": "x", "applies_to": list(scope),
                             "colors": ["#%02x%02x%02x" % c for c in colors]}))
    return p


def _sheet_colors(ws):
    img = load_img(ws, SHEET)
    return sorted({c[:3] for _, c in img.getcolors(img.width * img.height) if c[3] > 0})


def test_extra_palette_accepts_a_sprite_wholly_inside_it(ws, tmp_path):
    img = load_img(ws, SHEET)
    img.putpixel((20, 30), (1, 2, 3, 255))
    save_img(ws, SHEET, img)
    extra = _extra(tmp_path, _sheet_colors(ws))
    codes = {i.code for i in Validator(ROOT / "schemas", PALETTE, extra_palettes=[extra]).run([ws.root]).issues}
    assert "E_IMAGE_PALETTE" not in codes


def test_sprite_mixing_two_palettes_fails(ws, tmp_path):
    img = load_img(ws, SHEET)
    img.putpixel((20, 30), (1, 2, 3, 255))
    save_img(ws, SHEET, img)
    extra = _extra(tmp_path, [(1, 2, 3), (4, 5, 6)])  # holds the new colour but not the rest
    codes = {i.code for i in Validator(ROOT / "schemas", PALETTE, extra_palettes=[extra]).run([ws.root]).issues}
    assert "E_IMAGE_PALETTE" in codes


def test_extra_palette_scope_is_respected(ws, tmp_path):
    img = load_img(ws, ATLAS)
    img.putpixel((0, 0), (1, 2, 3, 255))
    save_img(ws, ATLAS, img)
    extra = _extra(tmp_path, [(1, 2, 3)] + [c[:3] for _, c in img.getcolors(1 << 20) if c[3] > 0],
                   scope=("sprites",))
    codes = {i.code for i in Validator(ROOT / "schemas", PALETTE, extra_palettes=[extra]).run([ws.root]).issues}
    assert "E_IMAGE_PALETTE" in codes  # tileset may not use a sprites-only palette


def test_invalid_extra_palette(ws, tmp_path):
    bad = _extra(tmp_path, [(0, 0, 0)] * 3)
    result = Validator(ROOT / "schemas", PALETTE, extra_palettes=[bad]).run([ws.root])
    assert "E_PALETTE" in {i.code for i in result.issues} and result.palette == "invalid"


def test_repo_cast_palette_is_valid():
    from herencia_validator.art import load_palette
    colors, scope = load_palette(ROOT / "art" / "palette" / "herencia-cast.json", size=None)
    assert len(colors) == 64 and set(scope) == {"sprites"}


def test_child_build_expects_a_shorter_figure(ws):
    # The fixture figure is adult height: as a child it is too tall, and as an adult it passes.
    assert "W_SPRITE_HEIGHT" not in ws.codes()
    ws.edit(SPR, lambda d: sprite(d).update(build="child"))
    issues = [i for i in ws.run().issues if i.code == "W_SPRITE_HEIGHT"]
    assert issues and issues[0].args["hi"] == 39


def test_short_build_accepts_a_squat_adult(ws):
    # A short build allows 32 to 40 px: the adult-height fixture is above that range.
    ws.edit(SPR, lambda d: sprite(d).update(build="short"))
    issues = [i for i in ws.run().issues if i.code == "W_SPRITE_HEIGHT"]
    assert issues and issues[0].args["lo"] == 32 and issues[0].args["hi"] == 40


def test_voice_file_must_name_a_string_key(ws):
    voice = ws.root / "tst_core" / "assets" / "audio" / "voice" / "es_mx"
    voice.mkdir(parents=True)
    (voice / "tst_str_chr_a.ogg").write_bytes(b"OggS")
    (voice / "slow").mkdir()
    (voice / "slow" / "tst_str_chr_a.ogg").write_bytes(b"OggS")
    codes = ws.codes()
    assert "E_VOICE_KEY" not in codes and "W_ASSET_UNUSED" not in codes
    (voice / "tst_str_no_such_line.ogg").write_bytes(b"OggS")
    assert "E_VOICE_KEY" in ws.codes()
