#!/usr/bin/env python3
"""Lays out the main village grey-box and its approach road (docs/village-greybox.md).

A reversible layout trial from the reviewed area sheet (herencia-content
art-areas/main-village/AREA_SHEET.md). Plain shapes, neutral stand-in people, no story
content. Writes the generated parts of the public noncanonical pack content/village_greybox
and the trial routines file, then checks routes, lane widths and landmark sight lines:

    python tools/greybox/build_village.py                    (writes, prints the checks)
    python tools/greybox/build_village.py --picture out.png  (also draws an overview)
    python tools/greybox/build_village.py --check            (checks only, writes nothing)

Exit code 1 when a check fails.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import PROPS, T, Grid, Pack  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
PACK = REPO / "content" / "village_greybox"
ROUTINES = REPO / "content" / "village_greybox" / "routines" / "village.json"
NS = "vgb"
W, H = 90, 54
VIEW = (20, 11.25)  # cells on screen at 640x360

# Trial limits from the area sheet ("Never cumbersome"), in cells.
MAIN_STREET_MIN = 3   # 96 px
SIDE_LANE_MIN = 2     # 64 px


def layout() -> Grid:
    g = Grid(W, H, ".")
    # ---- Forest round the edges, the ravine and its two crossings.
    g.rect("f", 0, 0, W - 1, 3)
    g.rect("f", 0, 0, 19, 25)
    g.rect("f", 25, 4, 47, 12)
    g.rect("f", 48, 4, 89, 12)
    g.rect("f", 80, 13, 89, 53)
    g.rect("c", 20, 0, 20, H - 1)
    g.rect("c", 24, 0, 24, H - 1)
    g.rect("#", 21, 0, 23, H - 1)
    g.rect("b", 20, 30, 24, 33)          # the bridge into town (main line)
    g.rect("b", 20, 10, 24, 11)          # plank footbridge (forest way)
    g.rect("v", 25, 50, 79, 53)          # the lower valley, seen from the coffee edge
    g.rect("c", 25, 49, 79, 49)

    # ---- West bank: the approach road, the stop and the rural edge.
    g.rect("a", 8, 30, 19, 33)           # road to the bridge
    g.rect("a", 8, 34, 10, H - 1)        # road from the valley
    g.rect("g", 11, 26, 18, 29)          # stop frontage, safe of the road
    g.rect("g", 2, 27, 7, 29)            # parking bay
    g.rect("g", 1, 30, 7, 30)
    g.rect(",", 1, 41, 7, 42)            # plank house yard
    g.rect("t", 2, 46, 6, 50)
    g.rect("t", 13, 34, 16, 35)
    g.trail([(12, 25), (12, 19), (15, 14), (17, 11), (19, 10)], 2, ",", over="f.")   # forest way
    g.rect(".", 3, 14, 9, 19)            # forest clearing
    g.trail([(9, 16), (12, 17)], 2, ",", over="f.")
    g.trail([(11, 37), (14, 40), (14, 47), (17, 48)], 1, ",")                         # coffee trail
    # ---- East bank: main street, square, church terrace.
    g.rect("p", 25, 30, 47, 33)          # main street, 4 cells clear
    g.rect("p", 25, 34, 47, 35)          # pavement with parking bays and lamps
    g.rect("c", 25, 36, 47, 37)          # wall down to the coffee slope
    g.rect("s", 42, 36, 43, 37)          # steps down
    g.rect("p", 25, 28, 47, 29)          # shop fronts
    g.rect("c", 25, 25, 47, 27)          # terrace wall behind the shops
    g.rect("s", 33, 25, 34, 29)          # steps up to the hillside lane
    g.rect("g", 25, 22, 47, 24)          # hillside lane, 3 cells
    g.rect("d", 25, 13, 47, 21)          # houses and back gardens
    g.rect("e", 25, 17, 47, 17)          # hedges between houses and back gardens
    for x in (25, 26):                   # gap through to the back gardens
        g.rect("g", x, 17, x, 17)
    g.rect("g", 25, 18, 26, 21)          # side path to the back gardens
    g.rect("g", 36, 18, 36, 21)          # garden strip by the home (no way through)
    g.rect(",", 25, 14, 47, 15)          # back garden path
    g.rect(",", 25, 10, 27, 13)          # up to the footbridge
    g.rect("f", 28, 4, 47, 12)
    g.rect("p", 48, 13, 67, 23)          # church terrace
    g.rect("p", 48, 26, 67, 37)          # the square
    g.rect("c", 48, 24, 67, 25)
    g.rect("s", 55, 24, 60, 25)          # church steps
    g.rect("c", 48, 38, 67, 39)
    g.rect("s", 57, 38, 58, 39)          # square steps down to the coffee edge
    g.rect("p", 48, 22, 48, 24)
    # ---- Rooftops east of the terrace (optional way, drop back down to the east path).
    g.rect("c", 68, 13, 79, 25)
    g.rect("m", 69, 15, 76, 22)
    g.rect("s", 68, 17, 68, 18)          # from the terrace onto the roofs
    g.rect("h", 72, 23, 72, 25)          # one-way drop to the east path
    g.rect("g", 68, 26, 79, 27)          # east path from the square
    g.rect("g", 78, 28, 79, 41)          # down to the coffee edge
    g.trail([(79, 26), (82, 22), (84, 19)], 2, ",", over="f")                       # east forest way
    g.rect(".", 82, 15, 87, 19)          # forest lookout clearing
    # ---- Coffee edge: one loop through shade coffee below the square.
    g.rect("d", 25, 38, 47, 48)
    g.rect("d", 48, 40, 79, 48)
    g.rect("d", 68, 28, 77, 39)          # coffee right up to the square's east side
    g.rect("e", 68, 28, 68, 37)
    g.rect("g", 42, 38, 43, 47)          # from the street steps
    g.rect("g", 42, 47, 75, 48)          # along the bottom
    g.rect("g", 74, 40, 75, 47)          # up the east side
    g.rect("g", 57, 40, 79, 41)          # back to the square steps and the east path
    g.rect("g", 57, 40, 58, 40)
    g.rect(",", 60, 42, 67, 46)          # grower's yard

    # ---- Props. West bank.
    g.put("car", (3, 29))
    g.put("stop", (13, 29))
    g.put("stop_bench", (13, 28))
    g.put("route_board", (11, 29))
    g.put("parcels", (17, 27), (18, 27))
    g.put("lamp", (18, 29), (7, 29))
    g.put("plank_house", (2, 40))
    g.put("laundry", (1, 42))
    g.put("planter", (6, 41), (7, 42))
    g.put("banana", (0, 44))
    g.put("bamboo", (6, 39), (1, 37))
    g.put("posts", *[(7, y) for y in range(44, 53)], *[(11, y) for y in range(49, 53)])
    g.put("sign", (11, 47))
    for y in range(37, 51, 2):
        for x in (12, 16, 18):
            if g.at(x, y) == ".":
                g.put("coffee", (x, y))
    g.put("tree", (15, 39), (11, 44), (16, 51))
    g.put("fern", (17, 43))
    g.put("find", (18, 47))
    g.put("flowers", (13, 47), (6, 34), (2, 33))
    g.put("tree", (2, 37), (4, 25), (17, 25), (1, 22), (14, 22), (6, 13), (10, 23))
    g.put("find", (4, 15))
    g.put("tracks", (6, 17), (7, 16), (8, 18))
    g.put("fern", (2, 19), (7, 20))
    # ---- Main street: shops on the north side, fronts to the street.
    g.put("pharmacy", (25, 29))
    g.put("store", (29, 29))
    g.put("produce", (35, 29))
    g.put("bakery", (39, 29))
    g.put("print", (43, 29))
    g.put("awning", (35, 29))
    g.put("awning_b", (39, 29))
    g.put("crates", (38, 29), (47, 29))
    g.put("car_red", (27, 35))
    g.put("lamp", (32, 35), (40, 35), (46, 35))
    g.put("bench", (36, 35))
    # ---- Hillside homes.
    g.put("house", (27, 21))
    g.put("home", (31, 21))
    g.put("house_b", (37, 21))
    g.put("house", (41, 21))
    g.put("mat", (32, 22), (33, 22))
    g.put("planter", (35, 20), (35, 21), (36, 18))
    g.put("flowers", (35, 19), (45, 22), (46, 21))
    g.put("laundry", (27, 16), (39, 16))
    g.put("tank", (29, 14), (44, 14))
    g.put("bamboo", (46, 21))
    g.put("find", (46, 15))
    g.put("lamp", (30, 24), (45, 24))
    g.put("tree", (28, 12), (34, 12), (41, 12))
    # ---- Church terrace and square.
    g.put("church", (54, 22))
    g.put("tree", (49, 21), (65, 21), (49, 15), (65, 15))
    g.put("lamp", (52, 23), (63, 23))
    g.put("cafe", (49, 29))
    g.put("table", (53, 28), (53, 30), (54, 29))
    g.put("planter", (48, 29), (52, 29))
    g.put("kiosk", (57, 33))
    g.put("notices", (61, 27))
    g.put("house_b", (64, 30))
    g.put("bench", (52, 36), (62, 36))
    g.put("lamp", (49, 37), (55, 31), (61, 31), (66, 35))
    g.put("planter", (60, 36), (56, 36))
    # ---- Rooftops and the east forest.
    g.put("tank", (70, 16), (74, 16), (75, 21))
    g.put("laundry", (70, 19))
    g.put("find", (76, 15))
    g.put("find", (86, 16))
    g.put("tracks", (83, 18), (84, 17), (85, 19))
    g.put("tree", (82, 21), (86, 22), (77, 30), (80, 33))
    # ---- Coffee edge.
    for y in range(39, 47, 2):
        for x in range(45, 73, 3):
            if g.at(x, y) == "d":
                g.put("coffee", (x, y))
    for x, y in ((47, 44), (53, 42), (59, 46), (69, 43), (50, 40), (70, 45), (28, 46), (34, 40)):
        g.put("tree", (x, y))
    for y in range(38, 48, 2):
        for x in (27, 31, 35, 38):
            if g.at(x, y) == "d" and (x, y) not in ((28, 46), (34, 40)):
                g.put("coffee", (x, y))
    g.put("plank_house", (62, 45))
    g.put("parcels", (66, 46))
    g.put("flowers", (44, 41), (44, 45), (73, 44), (76, 41), (56, 41))
    g.put("bamboo", (77, 45), (40, 39))
    g.put("lamp", (60, 43), (76, 47))
    g.put("find", (32, 47))
    return g


# Named places routines use (cells are [column, row]).
PLACES = {
    "stop": [[14, 29], [15, 29], [16, 28]],
    "road_south": [[9, 52], [9, 45], [9, 38]],
    "street": [[28, 32], [37, 32], [45, 32]],  # walked through, never waited in
    "shopfront": [[27, 30], [31, 30], [37, 30], [41, 30], [45, 30]],
    "square": [[51, 35], [55, 34], [61, 33], [63, 27], [54, 27], [62, 29], [63, 35]],
    "play": [[54, 32], [61, 34], [56, 35], [60, 29], [53, 34], [62, 31]],
    "lane": [[28, 23], [35, 23], [40, 23], [44, 22]],
    "coffee": [[44, 40], [44, 44], [48, 46], [52, 42], [56, 44], [68, 42], [72, 46], [76, 44]],
    "terrace": [[50, 19], [64, 19], [57, 14], [50, 14], [64, 14]],  # never in front of the church door
}


def check(g: Grid) -> bool:
    """Prints the route, width and sight checks. True when all pass."""
    speed = json.loads((REPO / "game/config/tuning.json").read_text())["movement"]["walk_speed_px_s"]
    blocked = g.blocked()
    ok = True
    print("Routes (shortest walk, seconds at %d px/s):" % speed)
    routes = [
        ("stop to the bridge", (15, 30), (24, 31)),
        ("bridge to the church door", (24, 31), (57, 23)),
        ("road end to the church door", (9, 52), (57, 23)),
        ("square to the home door", (55, 30), (32, 23)),
        ("stop to the home door", (15, 30), (32, 23)),
        ("square to the coffee edge", (55, 30), (60, 47)),
        ("square to the east forest lookout", (55, 30), (85, 17)),
        ("stop to the forest clearing", (15, 29), (5, 16)),
        ("back gardens to the footbridge", (30, 15), (22, 10)),
        ("roofs: terrace to the drop, then the square", (66, 18), (72, 26)),
    ]
    for name, a, b in routes:
        n = g.route(a, b, blocked=blocked)
        ok &= n is not None
        print(f"  {name:44s} {'NO ROUTE' if n is None else f'{n:3d} cells {n * T / speed:5.1f} s'}")
    # Loops: the walk out one way and back the other must both exist.
    print("Loops (out and back by the other side):")
    loops = [
        ("hillside homes", (55, 30), (40, 23), [(48, 22), (48, 23), (48, 24)], [(33, 27), (34, 27)]),
        ("coffee edge", (55, 30), (60, 47), [(57, 38), (58, 38)], [(42, 37), (43, 37)]),
    ]
    for name, a, b, cut1, cut2 in loops:
        one, two = g.route(a, b, cut1, blocked), g.route(a, b, cut2, blocked)
        ok &= one is not None and two is not None
        print(f"  {name:44s} {'BROKEN' if None in (one, two) else f'{one} and {two} cells'}")
    print("Clear widths (cells; main street needs %d, lanes %d):" % (MAIN_STREET_MIN, SIDE_LANE_MIN))
    widths = [
        ("main street", [(x, 31) for x in range(25, 48)], "x", MAIN_STREET_MIN),
        ("bridge", [(x, 31) for x in range(20, 25)], "x", MAIN_STREET_MIN),
        ("road", [(9, y) for y in range(34, 53)], "y", MAIN_STREET_MIN),
        ("hillside lane", [(x, 22) for x in range(25, 48)], "x", SIDE_LANE_MIN),
        ("steps to the lane", [(33, y) for y in range(25, 30)], "y", SIDE_LANE_MIN),
        ("church steps", [(57, y) for y in (24, 25)], "y", MAIN_STREET_MIN),
        ("coffee path, west", [(42, y) for y in range(38, 47)], "y", SIDE_LANE_MIN),
        ("coffee path, bottom", [(x, 47) for x in range(44, 74)], "x", SIDE_LANE_MIN),
        ("coffee path, east", [(74, y) for y in range(40, 47)], "y", SIDE_LANE_MIN),
        ("coffee path, top", [(x, 40) for x in range(59, 74)], "x", SIDE_LANE_MIN),
        ("east path", [(x, 26) for x in range(68, 78)], "x", SIDE_LANE_MIN),
        ("square steps down", [(57, y) for y in (38, 39)], "y", SIDE_LANE_MIN),
    ]
    for name, cells, axis, need in widths:
        n = g.clear_width(cells, axis, blocked)
        ok &= n >= need
        print(f"  {name:44s} {n} {'ok' if n >= need else 'TOO NARROW'}")
    # Every named place must be standable and reachable from the stop.
    for k, cells in PLACES.items():
        for c in cells:
            if g.route((15, 29), tuple(c), blocked=blocked) is None:
                ok = False
                print(f"  place {k} {c}: NO ROUTE")
    # Church sight lines: share of standable cells whose screen shows part of the church.
    cx, cy = next((x, y) for p, x, y in g.props if p == "church")
    c, r = PROPS["church"][:2]
    church = (cx * T, (cy - r + 1) * T, (cx + c) * T, (cy + 1) * T)
    town = [(x, y) for y in range(H) for x in range(25, 80) if (x, y) not in blocked]
    seen = 0
    for x, y in town:
        px = min(max(x * T + 16, VIEW[0] * T / 2), W * T - VIEW[0] * T / 2)
        py = min(max(y * T + 26, VIEW[1] * T / 2), H * T - VIEW[1] * T / 2)
        view = (px - VIEW[0] * T / 2, py - VIEW[1] * T / 2, px + VIEW[0] * T / 2, py + VIEW[1] * T / 2)
        if view[0] < church[2] and church[0] < view[2] and view[1] < church[3] and church[1] < view[3]:
            seen += 1
    print(f"Church on screen from {seen * 100 // len(town)}% of standable town cells (east bank)")
    return ok


def maps(g: Grid) -> list:
    return [{
        "id": f"{NS}.map.village", "tileset": f"{NS}.ts.greybox", "auto_decals": False, "legend": g.legend(),
        "terrain": ["".join(r) for r in g.rows], "start": "parada",
        "spawns": [{"id": "parada", "cell": [15, 30], "facing": "right"},
                   {"id": "plaza", "cell": [55, 30], "facing": "up"},
                   {"id": "casa", "cell": [32, 23], "facing": "up"}],
        "objects": [{"id": "rutas", "cell": [11, 29], "dialogue": f"{NS}.dlg.rutas"},
                    {"id": "avisos", "cell": [61, 27], "dialogue": f"{NS}.dlg.avisos"},
                    {"id": "letrero_camino", "cell": [11, 47], "dialogue": f"{NS}.dlg.letrero"},
                    {"id": "hallazgo_cafetal", "cell": [18, 47], "dialogue": f"{NS}.dlg.hallazgo"},
                    {"id": "hallazgo_claro", "cell": [4, 15], "dialogue": f"{NS}.dlg.hallazgo"},
                    {"id": "hallazgo_jardin", "cell": [46, 15], "dialogue": f"{NS}.dlg.hallazgo"},
                    {"id": "hallazgo_azotea", "cell": [76, 15], "dialogue": f"{NS}.dlg.hallazgo"},
                    {"id": "hallazgo_mirador", "cell": [86, 16], "dialogue": f"{NS}.dlg.hallazgo"},
                    {"id": "hallazgo_ladera", "cell": [32, 47], "dialogue": f"{NS}.dlg.hallazgo"}],
        "tiles": g.tiles()}]


def main() -> int:
    g = layout()
    ok = check(g)
    if "--check" in sys.argv:
        return 0 if ok else 1
    pack = Pack(PACK, NS, f"{NS}.ts.greybox")
    im, place = pack.build_tileset()
    pack.build_creatures()
    pack.write("maps/village.json", {"kind": "maps", "schema_version": "0.1", "maps": maps(g)})
    if ROUTINES.exists():
        doc = json.loads(ROUTINES.read_text(encoding="utf-8"))
        for crowd in doc["crowds"]:
            if crowd.get("map") == f"{NS}.map.village":
                crowd["places"] = PLACES
        ROUTINES.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    if "--picture" in sys.argv:
        g.picture(im, place, sys.argv[sys.argv.index("--picture") + 1])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
