extends RefCounted
## SpanishText and IntentMatcher: shared normalization vectors (T-6), every Pueblo de Pruebas
## match test (including the `unclear` cases the Python validator still skips) and the
## near-miss guards (negation, minimal pairs, ñ never crossed).

const VECTORS := "res://../tests/vectors/normalize.json"

var reg: ContentRegistry
var m: IntentMatcher


func setup(_t: SceneTree) -> void:
	reg = ContentRegistry.new()
	reg.load_pack(ProjectSettings.globalize_path("res://").path_join("../content/pueblo_de_pruebas").simplify_path())
	m = IntentMatcher.new(reg)


func test_shared_normalization_vectors() -> String:
	var path := ProjectSettings.globalize_path(VECTORS).simplify_path()
	var data = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not data is Dictionary:
		return "vectors not readable at %s" % path
	var prot := SpanishText.protected_forms(data["minimal_pairs"])
	var bad := PackedStringArray()
	for c in data["cases"]:
		var got := SpanishText.normalize(c["input"], prot)
		if got != c["expect"]:
			bad.append("%s -> %s (want %s)" % [c["input"].c_escape(), got, c["expect"]])
	return "" if bad.is_empty() and data["cases"].size() >= 20 else "; ".join(bad)


func test_pack_match_tests() -> String:
	if reg.match_tests.is_empty():
		return "no match tests loaded: %s" % [reg.errors]
	var bad := PackedStringArray()
	var n := 0
	for doc in reg.match_tests:
		for c in doc["cases"]:
			n += 1
			var r := m.match_text(c["input"], c.get("candidates", []))
			var exp: Dictionary = c["expect"]
			var want: String = exp["intent"] if exp.has("intent") else exp["result"]
			var got: String = r["intent"] if r["result"] == "intent" else r["result"]
			if got != want:
				bad.append("%s: got %s want %s" % [c["id"], got, want])
	return "" if bad.is_empty() and n >= 16 else "%d cases; %s" % [n, "; ".join(bad)]


func _r(text: String, cands: Array = []) -> String:
	var r := m.match_text(text, cands)
	return r["intent"] if r["result"] == "intent" else r["result"]


func test_near_miss_is_unclear_never_accepted() -> String:
	var cases := {
		"grasias": "unclear",           # typo of gracias
		"quiero el pna": "unclear",     # typo inside a slot value
		"muchas grasias": "unclear",
		"entiendo": "no_match",         # negation stays strict
		"no entiendoo": "unclear",      # typo, negation kept on both sides
		"si": "no_match",               # minimal pair: no accent, never steered to sí
		"tu": "no_match",
		"hol": "no_match",              # too short to guess
		"quiero tortillas": "no_match", # unlisted slot value
	}
	var bad := PackedStringArray()
	for t in cases:
		if _r(t) != cases[t]:
			bad.append("%s -> %s want %s" % [t, _r(t), cases[t]])
	return "; ".join(bad)


func test_candidates_restrict_matching() -> String:
	var msg := ""
	if _r("hola", ["pdp.int.thanks"]) != "no_match":
		msg += "hola matched outside candidates; "
	if _r("grasias", ["pdp.int.greet"]) != "no_match":
		msg += "near miss looked outside candidates; "
	if _r("Hola", ["pdp.int.greet", "pdp.int.refuse"]) != "pdp.int.greet":
		msg += "hola not greet; "
	return msg


func test_slot_expansion() -> String:
	var e := IntentMatcher.expand("Quiero {item}, por favor", [{"name": "item", "values": [{"text": "el pan"}, {"text": "agua"}]}])
	return "" if e == ["Quiero el pan, por favor", "Quiero agua, por favor"] else str(e)


func test_n_tilde_never_crossed() -> String:
	var mm := IntentMatcher.new()
	mm.build({"x.int.year": {"formulations": [{"text": "un año"}]}}, [])
	var msg := ""
	if mm.match_text("un ano")["result"] != "no_match":
		msg += "ano matched or was steered to año; "
	if mm.match_text("UN AÑO")["result"] != "intent":
		msg += "AÑO did not match; "
	return msg
