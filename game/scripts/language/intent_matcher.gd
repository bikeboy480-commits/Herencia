## Matches typed Spanish to authored intents (content-authoring-spec.md section 8).
##
## Exact first: the normalized input must equal a normalized, slot-expanded formulation of
## exactly one candidate intent. Then a conservative near-miss check that can only ever
## return "unclear" (clarification, never acceptance and never a penalty):
## - edit distance 1 for inputs of 4 to 7 letters, 2 for 8 or more;
## - never across negation (both sides must have the same negation tokens);
## - never across a minimal pair form or ñ (those letters must match exactly);
## - the near-miss must point at a single candidate intent.
## Result: {result: "intent" | "no_match" | "unclear", intent: String}; an "intent" result
## also carries `formulation`, the ID of the first formulation of that intent whose text
## (after slot expansion and normalization) equals the input, for the LearnerModel. "unclear" also
## carries `near` (the intent it resembled) for logs and tests; it is never accepted.
## An "intent" result also carries `slots`: slot name -> value ID (`value` in the lexicon) of
## the slot values that produced the matched surface, for answer routing (D-040). Values
## without an ID are left out.
## The Python validator still skips `unclear` match tests; porting this rule there is T-6.
class_name IntentMatcher
extends RefCounted

const MAX_EXPANSIONS := 500

## normalized surface -> Array of intent ids
var _table: Dictionary = {}
## intent id -> Array of normalized surfaces
var _surfaces: Dictionary = {}
## intent id -> {normalized surface: formulation id}
var _formulation_of: Dictionary = {}
## intent id -> {normalized surface: {slot name: value id}}
var _slots_of: Dictionary = {}
var _protected: Dictionary = {}


func _init(registry: ContentRegistry = null) -> void:
	if registry != null:
		build(registry.intents, registry.minimal_pairs)


func build(intents: Dictionary, minimal_pairs: Array) -> void:
	_table.clear()
	_surfaces.clear()
	_formulation_of.clear()
	_slots_of.clear()
	_protected = SpanishText.protected_forms(minimal_pairs)
	for intent_id in intents:
		var list: Array = []
		var forms: Dictionary = {}
		var picks: Dictionary = {}
		_formulation_of[intent_id] = forms
		_slots_of[intent_id] = picks
		for fm in intents[intent_id].get("formulations", []):
			for ex in expand_with_slots(str(fm.get("text", "")), fm.get("slots", [])):
				var key := SpanishText.normalize(str(ex["text"]), _protected)
				if key == "" or key in list:
					continue
				list.append(key)
				forms[key] = str(fm.get("id", ""))
				if not ex["slots"].is_empty():
					picks[key] = ex["slots"]
				var ids: Array = _table.get_or_add(key, [])
				if not intent_id in ids:
					ids.append(intent_id)
		_surfaces[intent_id] = list


func normalize(text: String) -> String:
	return SpanishText.normalize(text, _protected)


## candidates: intent ids in play. Empty means every loaded intent.
func match_text(input: String, candidates: Array = []) -> Dictionary:
	var key := normalize(input)
	if key == "":
		return {"result": "no_match", "intent": ""}
	var pool: Array = candidates if not candidates.is_empty() else _surfaces.keys()
	var hits: Array = []
	for id in _table.get(key, []):
		if id in pool:
			hits.append(id)
	if hits.size() == 1:
		return {"result": "intent", "intent": hits[0], "formulation": _formulation_of[hits[0]].get(key, ""),
			"slots": _slots_of[hits[0]].get(key, {}).duplicate()}
	if hits.size() > 1:
		# The validator rejects ambiguous formulations; treat a leak as uncertain, never a guess.
		return {"result": "unclear", "intent": "", "near": ""}
	var near := _near_miss(key, pool)
	if near != "":
		return {"result": "unclear", "intent": "", "near": near}
	return {"result": "no_match", "intent": ""}


func _near_miss(key: String, pool: Array) -> String:
	var letters := key.replace(" ", "").length()
	if letters < 4:
		return ""
	var budget := 1 if letters < 8 else 2
	var found := ""
	for id in pool:
		for surface in _surfaces.get(id, []):
			if absi(surface.length() - key.length()) > budget:
				continue
			if not _same_guarded_tokens(key, surface):
				continue
			if _distance(key, surface, budget) <= budget:
				if found != "" and found != id:
					return ""  # resembles two intents: do not steer either way
				found = id
	return found


## Negation tokens, minimal pair forms and ñ must agree exactly between the two texts.
func _same_guarded_tokens(a: String, b: String) -> bool:
	var ta := a.split(" ", false)
	var tb := b.split(" ", false)
	var ga := []
	var gb := []
	for t in ta:
		if t in SpanishText.NEGATION or _protected.has(t):
			ga.append(t)
	for t in tb:
		if t in SpanishText.NEGATION or _protected.has(t):
			gb.append(t)
	if ga != gb:
		return false
	return a.count("ñ") == b.count("ñ")


## Levenshtein distance with early exit once every cell exceeds `cap`.
static func _distance(a: String, b: String, cap: int) -> int:
	var prev := PackedInt32Array()
	prev.resize(b.length() + 1)
	for j in b.length() + 1:
		prev[j] = j
	for i in range(1, a.length() + 1):
		var cur := PackedInt32Array()
		cur.resize(b.length() + 1)
		cur[0] = i
		var row_min := cur[0]
		for j in range(1, b.length() + 1):
			var cost := 0 if a[i - 1] == b[j - 1] else 1
			cur[j] = mini(mini(prev[j] + 1, cur[j - 1] + 1), prev[j - 1] + cost)
			row_min = mini(row_min, cur[j])
		if row_min > cap:
			return cap + 1
		prev = cur
	return prev[b.length()]


## Like expand(), with the value IDs used: [{text, slots: {slot name: value id}}].
static func expand_with_slots(text: String, slots: Array) -> Array:
	var out: Array = [{"text": text, "slots": {}}]
	for slot in slots:
		var name := str(slot.get("name", ""))
		var token := "{%s}" % name
		var next: Array = []
		for t in out:
			if not token in t["text"]:
				next.append(t)
				continue
			for v in slot.get("values", []):
				var picks: Dictionary = t["slots"].duplicate()
				if v.has("value"):
					picks[name] = str(v["value"])
				next.append({"text": str(t["text"]).replace(token, str(v.get("text", ""))), "slots": picks})
				if next.size() >= MAX_EXPANSIONS:
					break
		out = next
	return out


## Every surface text a formulation allows, with `{slot}` replaced by each listed value.
static func expand(text: String, slots: Array) -> Array:
	var out: Array = [text]
	for slot in slots:
		var token := "{%s}" % slot.get("name", "")
		var next: Array = []
		for t in out:
			if not token in t:
				next.append(t)
				continue
			for v in slot.get("values", []):
				next.append(t.replace(token, str(v.get("text", ""))))
				if next.size() >= MAX_EXPANSIONS:
					break
		out = next
	return out
