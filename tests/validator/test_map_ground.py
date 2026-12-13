"""Ground rules in the map legend (D-059): slow ground, ground over the feet, drops."""
MAPS = "maps/ground.json"
LEGEND = [{"char": "#", "terrain": "water", "solid": True},
          {"char": "h", "terrain": "drop", "solid": True, "drop": "down"},
          {"char": ".", "terrain": "grass"},
          {"char": "t", "terrain": "tall_grass", "speed": 0.8, "cover": {"color": "#466d43", "height": 13}}]


def _map(rows, legend=None):
    return {"kind": "maps", "schema_version": "0.1", "maps": [
        {"id": "tst.map.ground", "tileset": "tst.ts.village", "terrain": rows, "legend": legend or LEGEND,
         "start": "a", "spawns": [{"id": "a", "cell": [1, 1]}]}]}


def _codes(ws, doc):
    ws.write(MAPS, doc)
    return sorted({i.code for i in ws.run().issues if i.code in (
        "E_SCHEMA", "E_MAP_GROUND", "E_MAP_DROP", "W_MAP_DROP")})


def test_clean_ground_rules(ws):
    rows = ["#####", "#.t.#", "#.h.#", "#...#", "#####"]
    codes = _codes(ws, _map(rows))
    assert "E_MAP_GROUND" not in codes and "E_MAP_DROP" not in codes and "W_MAP_DROP" not in codes


def test_speed_and_cover_need_walkable_ground(ws):
    bad = [dict(e) for e in LEGEND]
    bad[0]["speed"] = 0.5
    assert "E_MAP_GROUND" in _codes(ws, _map(["#####", "#...#", "#####"], bad))


def test_drop_must_be_solid(ws):
    bad = [dict(e) for e in LEGEND]
    del bad[1]["solid"]
    assert "E_MAP_GROUND" in _codes(ws, _map(["#####", "#.h.#", "#...#", "#####"], bad))


def test_drop_must_land_on_open_ground(ws):
    assert "E_MAP_DROP" in _codes(ws, _map(["#####", "#...#", "#.h.#", "#.#.#", "#####"]))
    assert "E_MAP_DROP" in _codes(ws, _map(["#####", "#...#", "#.h.#"]))


def test_drop_nobody_can_reach(ws):
    assert "W_MAP_DROP" in _codes(ws, _map(["#####", "#.#.#", "#.h.#", "#...#", "#####"]))


def test_unknown_drop_direction(ws):
    bad = [dict(e) for e in LEGEND]
    bad[1]["drop"] = "up"
    assert "E_SCHEMA" in _codes(ws, _map(["#####", "#.h.#", "#...#", "#####"], bad))
