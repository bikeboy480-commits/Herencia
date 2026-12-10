"""Art quality metrics, rater agreement and spoiler safety of the art review tool."""
import json

from PIL import Image, ImageDraw

from herencia_validator import artreview, quality
from herencia_validator.quality import AssetReport, Region

DARK, SKIN, CLOTH, LIGHT = (30, 25, 30, 255), (200, 150, 120, 255), (60, 90, 160, 255), (240, 230, 200, 255)


def figure(draw, ox, oy, leg=0, height=44):
    """A crude outlined character in a 48x64 frame, feet at row 59."""
    top = 60 - height
    draw.rectangle((ox + 14, oy + top, ox + 33, oy + 59), fill=DARK)
    draw.rectangle((ox + 15, oy + top + 1, ox + 32, oy + top + 14), fill=SKIN)
    draw.rectangle((ox + 15, oy + top + 15, ox + 32, oy + 50), fill=CLOTH)
    draw.rectangle((ox + 16 + leg, oy + 51, ox + 22 + leg, oy + 58), fill=LIGHT)
    draw.rectangle((ox + 25 - leg, oy + 51, ox + 31 - leg, oy + 58), fill=LIGHT)


def sheet(walk_moves=True, heights=(44, 44, 44, 44)):
    img = Image.new("RGBA", (144, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for row, h in enumerate(heights):
        for col, leg in enumerate((0, -3, 3)):
            figure(d, col * 48, row * 64, leg if walk_moves else 0, h)
    return img


SPRITE = {
    "id": "tst.spr.a", "class": "character", "image": "assets/sprites/characters/a.png",
    "frame_size": [48, 64], "anchor": [24, 60],
    "animations": {
        "idle": {"rows": {"down": 0, "left": 1, "right": 2, "up": 3}, "sequence": [0], "frame_ms": 1000},
        "walk": {"rows": {"down": 0, "left": 1, "right": 2, "up": 3}, "sequence": [1, 0, 2, 0], "frame_ms": 133},
    },
}


# ---------------------------------------------------------------------- metrics

def test_upscaled_detects_art_drawn_at_2x():
    small = sheet().crop((0, 0, 48, 64)).resize((24, 32), Image.NEAREST)
    fake = small.resize((48, 64), Image.NEAREST)
    assert quality.upscaled(Region(fake)) == 1.0
    noise = Image.new("RGBA", (16, 16))
    noise.putdata([DARK if (x * 7 + y * 3) % 5 < 2 else LIGHT for y in range(16) for x in range(16)])
    assert quality.upscaled(Region(noise)) < 0.5
    assert "upscaled" in quality.threshold_flags(quality.image_metrics(fake))


def test_orphans_count_isolated_pixels():
    img = Image.new("RGBA", (10, 10), CLOTH)
    assert quality.orphans_per_1k(Region(img)) == 0
    img.putpixel((5, 5), LIGHT)
    assert quality.orphans_per_1k(Region(img)) == 10.0


def test_outline_contrast_and_breaks():
    img = sheet().crop((0, 0, 48, 64))
    contrast, breaks = quality.outline(Region(img))
    assert contrast > 50 and breaks == 0
    d = ImageDraw.Draw(img)
    d.rectangle((14, 20, 14, 50), fill=LIGHT)  # erase part of the left outline
    _, broken = quality.outline(Region(img))
    assert broken > 0.1


def test_stiff_walk_is_flagged():
    still = quality.sprite_metrics(sheet(walk_moves=False), SPRITE)
    moving = quality.sprite_metrics(sheet(walk_moves=True), SPRITE)
    assert still["walk_motion"] == 0
    assert "walk_motion" in quality.threshold_flags(still)
    assert moving["walk_motion"] > quality.THRESHOLDS["walk_motion"]
    assert "walk_motion" not in quality.threshold_flags(moving)


def test_legs_only_walk_with_a_bob_is_flagged_but_arm_swing_is_not():
    legs_only = sheet(walk_moves=True)
    bob = Image.new("RGBA", legs_only.size, (0, 0, 0, 0))
    for row in range(4):  # step frames ride 1 px higher than neutral: a bob, no upper-body change
        bob.alpha_composite(legs_only.crop((0, row * 64, 48, row * 64 + 64)), (0, row * 64))
        for col in (1, 2):
            bob.alpha_composite(legs_only.crop((col * 48, row * 64 + 1, col * 48 + 48, row * 64 + 64)),
                                (col * 48, row * 64))
    m = quality.sprite_metrics(bob, SPRITE)
    assert m["walk_motion"] > quality.THRESHOLDS["walk_motion"]
    assert m["walk_upper_motion"] < 0.02
    assert "walk_upper_motion" in quality.threshold_flags(m)

    swing = sheet(walk_moves=True)
    d = ImageDraw.Draw(swing)
    for row in range(4):
        for col, dy in ((1, -6), (2, 6)):
            for x in (8, 34):  # both arms, 6 px wide
                d.rectangle((col * 48 + x, row * 64 + 26 + dy, col * 48 + x + 5, row * 64 + 38 + dy), fill=SKIN)
    m = quality.sprite_metrics(swing, SPRITE)
    assert m["walk_upper_motion"] > quality.THRESHOLDS["walk_upper_motion"]


def test_direction_height_drift_is_flagged():
    m = quality.sprite_metrics(sheet(heights=(44, 44, 44, 36)), SPRITE)
    assert m["direction_height_range"] == 8
    assert "direction_height_range" in quality.threshold_flags(m)
    assert quality.sprite_metrics(sheet(), SPRITE)["direction_height_range"] == 0


def test_seam_ratio_catches_tiles_that_do_not_wrap():
    flat = Image.new("RGBA", (32, 32), CLOTH)
    assert quality.seam_ratio(Region(flat)) == 0
    ramp = Image.new("RGBA", (32, 32))
    ramp.putdata([(x * 8, x * 8, x * 8, 255) for y in range(32) for x in range(32)])
    assert quality.seam_ratio(Region(ramp)) > quality.THRESHOLDS["seam_ratio"]


def test_outliers_need_enough_references():
    refs = [AssetReport(f"r{i}", "p", "sprite:character", False, {"colors": 30 + i}) for i in range(3)]
    odd = AssetReport("x", "p", "sprite:character", False, {"colors": 8})
    assert quality.outlier_flags(odd, refs) == ["outlier:colors"]
    assert quality.outlier_flags(odd, refs[:2]) == []
    other_kind = AssetReport("y", "p", "tileset", False, {"colors": 8})
    assert quality.outlier_flags(other_kind, refs) == []


# ---------------------------------------------------------------------- agreement

def ratings(matt, claude):
    return {"format": "herencia.art_ratings",
            "raters": {"matt": {k: {"overall": v} for k, v in matt.items()},
                       "claude": {k: {"overall": v} for k, v in claude.items()}}}


def test_agreement_summary_and_trust_bar():
    keys = [f"a{i}" for i in range(10)]
    matt = dict(zip(keys, [1, 2, 2, 3, 3, 3, 4, 4, 5, 5]))
    close = dict(zip(keys, [1, 2, 3, 3, 3, 4, 4, 4, 5, 4]))
    g = artreview.agreement(ratings(matt, close))
    assert g["summary"]["shared"] == 10 and g["summary"]["within_one"] == 1.0
    assert g["summary"]["spearman"] > 0.9 and g["summary"]["meets_trust_bar"]

    flipped = dict(close, a9=1)  # Matt 5, Claude 1: an opposite call
    g = artreview.agreement(ratings(matt, flipped))
    assert g["summary"]["opposite_calls"] == 1 and not g["summary"]["meets_trust_bar"]

    few = artreview.agreement(ratings({"a": 4, "b": 2, "c": 3}, {"a": 4, "b": 2, "c": 3}))
    assert few["summary"]["exact"] == 1.0 and not few["summary"]["meets_trust_bar"]


def test_spearman_handles_ties_and_constants():
    assert artreview.spearman([1, 2, 3], [1, 2, 3]) == 1.0
    assert artreview.spearman([3, 3, 3], [1, 2, 3]) is None
    assert artreview.spearman([1, 2], [1, 2]) is None


# ---------------------------------------------------------------------- packs and spoiler safety

def make_pack(root, name, visibility):
    pack = root / name
    (pack / "sprites").mkdir(parents=True)
    (pack / "assets/sprites/characters").mkdir(parents=True)
    (pack / "manifest.json").write_text(json.dumps({"id": name, "namespace": name, "visibility": visibility}))
    s = dict(SPRITE, id=f"{name}.spr.secret_name")
    (pack / "sprites/sprites.json").write_text(json.dumps({"kind": "sprites", "sprites": [s]}))
    sheet().save(pack / s["image"])
    return pack


def test_sealed_assets_are_redacted_and_never_in_the_sheet(tmp_path):
    make_pack(tmp_path, "pubpack", "public")
    make_pack(tmp_path, "hidpack", "sealed")
    items = artreview.collect([tmp_path])
    artreview.apply_flags(items, {"raters": {}})
    text = json.dumps(artreview.report_dict(items))
    assert "pubpack.spr.secret_name" in text
    assert "hidpack" not in text and text.count("sealed:") >= 2
    html = artreview.sheet_html(items)
    assert "pubpack.spr.secret_name" in html and "hidpack" not in html
    assert html.count("data:image/png") == 1
    revealed = json.dumps(artreview.report_dict(items, reveal=True))
    assert "hidpack.spr.secret_name" in revealed


def test_matt_approvals_become_references(tmp_path):
    for i in range(3):
        make_pack(tmp_path, f"ref{i}", "public")
    odd = make_pack(tmp_path, "odd", "public")
    noisy = Image.new("RGBA", (144, 256))
    noisy.putdata([(x * 37 % 256, y * 53 % 256, (x * y) % 256, 255) for y in range(256) for x in range(144)])
    noisy.save(odd / SPRITE["image"])
    items = artreview.collect([tmp_path])
    approved = {"raters": {"matt": {f"ref{i}.spr.secret_name": {"overall": 4} for i in range(3)}}}
    refs = artreview.apply_flags(items, approved)
    assert len(refs) == 3
    flags = {rep.asset: rep.flags for rep, _, _ in items}
    assert any(f.startswith("outlier:") for f in flags["odd.spr.secret_name"])
    assert not any(f.startswith("outlier:") for f in flags["ref0.spr.secret_name"])


def test_cli_runs_on_repo_content(capsys):
    assert artreview.main(["--format", "json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert any(a["asset"].startswith("pdp.spr.") for a in out["assets"])
    assert artreview.main(["--agreement"]) == 0
