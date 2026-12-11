"""The sheet importer: shrinking a picture to a contract sheet, and catching limps and swapped sides."""
import random

import pytest
from PIL import Image, ImageDraw

from conftest import ROOT
from herencia_validator import art, sheetimport as si

PALETTE, _ = art.load_palette(ROOT / "art" / "palette" / "herencia-48.json")
OUTLINE, HAIR, SKIN, SHIRT = (25, 29, 39), (81, 51, 45), (228, 177, 138), (50, 125, 128)
NEAR, FAR, ROLL, WHITE = (142, 102, 56), (80, 57, 44), (222, 182, 95), (248, 235, 197)
S = 8  # source pixels per game pixel


def figure(view, step, limp=False, swapped=False):
    """A 46 px tall figure in a 48x46 cell. Its bedroll is under the character's left arm."""
    im = Image.new("RGBA", (48, 46))
    d = ImageDraw.Draw(im)

    def box(x0, y0, x1, y1, c):
        d.rectangle((x0, y0, x1, y1), fill=OUTLINE)
        d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=c)

    second = step == 2 and not limp
    if view in ("front", "back"):
        lead = 0 if step == 0 else (1 if second else -1)
        for side, x in ((-1, 16), (1, 24)):
            box(x, 30, x + 7, 45 if lead in (0, side) else 41, NEAR)
    else:
        ahead = -1 if view == "left" else 1
        if step == 0:
            box(19, 30, 28, 45, NEAR)
        else:
            near = -ahead if second else ahead
            for side, x in ((-1, 12), (1, 26)):
                box(x, 33, x + 9, 45, NEAR if side == near else FAR)
    box(15, 14, 32, 34, SHIRT)
    d.rectangle((22, 18, 25, 24), fill=WHITE)
    box(14, 0, 33, 15, HAIR if view == "back" else SKIN)
    d.rectangle((15, 1, 32, 5), fill=HAIR)
    shown = {"front": (30, 37), "back": (10, 17), "left": (20, 27), "right": None}
    if swapped:
        shown["left"], shown["right"] = None, (20, 27)
    if shown[view]:
        box(shown[view][0], 22, shown[view][1], 28, ROLL)
    return im


def picture(background=None, noise=4, count=12, **kw):
    """The figures enlarged and made noisy, the way a generated picture looks."""
    rng = random.Random(1)
    img = Image.new("RGBA", (3 * 60 * S, 4 * 56 * S), background or (0, 0, 0, 0))
    for i in range(count):
        r, c = divmod(i, 3)
        big = figure(("front", "left", "right", "back")[r], c, **kw).resize((48 * S, 46 * S), Image.NEAREST)
        img.alpha_composite(big, ((c * 60 + 6) * S, (r * 56 + 5) * S))
    if noise:
        px = img.load()
        for _ in range(60000):
            x, y = rng.randrange(img.width), rng.randrange(img.height)
            p = px[x, y]
            if p[3]:
                px[x, y] = tuple(max(0, min(255, v + rng.randint(-noise, noise))) for v in p[:3]) + (255,)
    return img


@pytest.fixture(scope="module")
def snap():
    return si.Snapper(PALETTE)


@pytest.fixture(scope="module")
def clean(snap):
    return si.shrink(picture(), snap)


def test_shrinks_to_the_contract(clean):
    sheet = si.assemble(clean)
    assert sheet.size == (144, 256)
    assert {p[:3] for _, p in sheet.getcolors(1 << 16) if p[3]} <= PALETTE
    assert {p[3] for _, p in sheet.getcolors(1 << 16)} == {0, 255}
    for r in range(4):
        _, top, _, bottom = clean[0, r].getchannel("A").getbbox()
        assert (bottom, bottom - top) == (60, 46)
    assert si.problems(clean) == []


def test_light_background_is_removed_but_light_clothes_stay(snap, clean):
    frames = si.shrink(picture((255, 255, 255, 255)), snap)
    assert frames[0, 0].getpixel((0, 0))[3] == 0
    shirt = frames[0, 0].getpixel((21, 35))  # the bedroll moves the body left of center
    assert shirt == clean[0, 0].getpixel((21, 35)) and shirt[:3] == WHITE


def test_limps_are_found_and_fixed(snap):
    frames = si.shrink(picture(limp=True), snap)
    assert si.problems(frames) == ["limp_front", "limp_left", "limp_right", "limp_back"]
    body = [frames[2, r].crop((0, 0, 48, 47)).tobytes() for r in range(4)]
    si.alternate_steps(frames, si.limping_rows(frames))
    assert si.problems(frames) == []
    assert body == [frames[2, r].crop((0, 0, 48, 47)).tobytes() for r in range(4)]
    for r in (1, 2):  # the shirt hem on the hip row keeps its color
        assert frames[2, r].getpixel((24, 47))[:3] == frames[1, r].getpixel((24, 47))[:3] == SHIRT
    assert {p[:3] for _, p in si.assemble(frames).getcolors(1 << 16) if p[3]} <= PALETTE


def test_swapped_sides_are_found_and_fixed(snap):
    frames = si.shrink(picture(swapped=True), snap)
    assert si.problems(frames) == ["swapped_sides"]
    si.swap_sides(frames)
    assert si.problems(frames) == []


def test_wrong_layout_is_refused(snap):
    with pytest.raises(si.SheetError, match="found 11"):
        si.shrink(picture(count=11), snap)
    with pytest.raises(si.SheetError):
        si.shrink(Image.new("RGBA", (400, 400), (255, 255, 255, 255)), snap)


def test_cli_fixes_and_never_prints_file_names(tmp_path, capsys):
    src, out = tmp_path / "secret_name.png", tmp_path / "secret_out.png"
    picture(limp=True, swapped=True).save(src)
    eyes = ["21,26,22"] * 3
    assert si.main([str(src), str(out), "--fix", "auto", "--eyes", *eyes]) == 0
    text = capsys.readouterr().out
    assert "fixed: sides" in text and "fixed: steps in 4 rows" in text and "secret" not in text
    with Image.open(out) as im:
        assert im.getpixel((21, 22)) == (25, 29, 39, 255)
    assert si.main([str(out), "--check"]) == 0
    assert si.main([str(tmp_path / "missing_secret.png"), "--check"]) == 2
    assert "secret" not in capsys.readouterr().err


def test_check_reports_a_bad_finished_sheet(tmp_path, snap):
    bad = tmp_path / "bad.png"
    si.assemble(si.shrink(picture(limp=True), snap)).save(bad)
    assert si.main([str(bad), "--check"]) == 1


def test_legs_from_keeps_what_hangs_below_the_hips(tmp_path, snap):
    frames = si.shrink(picture(limp=True), snap)
    bottle = [(x, y) for x in range(18, 21) for y in range(46, 51)]
    for c in range(3):
        for xy in bottle:
            frames[c, 0].putpixel(xy, (101, 81, 126, 255))
    src, out = tmp_path / "a.png", tmp_path / "b.png"
    si.assemble(frames).save(src)
    assert si.main([str(src), str(out), "--fix", "auto", "--legs-from", "51"]) == 0  # a finished sheet as source
    with Image.open(out) as im:
        fixed = si.split(im)
    purple = [(x, y) for y in range(64) for x in range(48) if fixed[2, 0].getpixel((x, y))[:3] == (101, 81, 126)]
    assert sorted(purple) == sorted(bottle)
    assert "limp_front" not in si.problems(fixed)


def test_shipped_walks_do_not_limp():
    sheets = sorted((ROOT / "content" / "pueblo_de_pruebas" / "assets" / "sprites" / "characters").glob("*.png"))
    assert len(sheets) >= 6
    for path in sheets:
        with Image.open(path) as im:
            assert si.problems(si.split(im)) == [], path.name
