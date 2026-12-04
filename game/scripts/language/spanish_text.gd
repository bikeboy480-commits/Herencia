## Spanish matching normalization. Runtime port of
## tools/validator/herencia_validator/normalize.py (content-authoring-spec.md section 8.1).
## Shared vectors in tests/vectors/normalize.json keep the two in step (T-6).
##
## 1. Compose common decomposed sequences (vowel + combining acute or diaeresis, n + tilde).
##    GDScript has no Unicode NFC, so this covers the Spanish letters; input typed on a
##    keyboard and JSON content are normally composed already.
## 2. Lowercase. 3. Punctuation to spaces. 4. Collapse whitespace.
## 5. Strip accents from every token except protected minimal pair forms. ñ never changes.
class_name SpanishText
extends RefCounted

const PUNCT := "¿?¡!.,;:\"'()«»…“”‘’-"
const NEGATION := ["no", "nunca", "jamás", "jamas", "tampoco", "ni"]
const _ACCENTS := {
	"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ü": "u",
	"à": "a", "è": "e", "ì": "i", "ò": "o", "ù": "u", "ï": "i",
}
const _COMPOSE := {
	"á": "á", "é": "é", "í": "í", "ó": "ó", "ú": "ú",
	"Á": "Á", "É": "É", "Í": "Í", "Ó": "Ó", "Ú": "Ú",
	"ü": "ü", "Ü": "Ü", "ï": "ï", "ñ": "ñ", "Ñ": "Ñ",
}


static func tokens(text: String) -> PackedStringArray:
	var t := text
	for seq in _COMPOSE:
		t = t.replace(seq, _COMPOSE[seq])
	t = t.to_lower()
	for ch in PUNCT:
		t = t.replace(ch, " ")
	# Any combining mark left over (U+0300 to U+036F) is dropped.
	var out := ""
	for i in t.length():
		var c := t.unicode_at(i)
		if c >= 0x300 and c <= 0x36f:
			continue
		out += t[i] if not (c == 9 or c == 10 or c == 13) else " "
	return out.split(" ", false)


static func strip_accents(token: String) -> String:
	var out := ""
	for ch in token:
		out += _ACCENTS.get(ch, ch)
	return out


static func normalize(text: String, protected: Dictionary = {}) -> String:
	var parts := PackedStringArray()
	for tok in tokens(text):
		parts.append(tok if protected.has(tok) else strip_accents(tok))
	return " ".join(parts)


## Protected forms (a set as Dictionary keys) from minimal pair form lists.
static func protected_forms(minimal_pairs: Array) -> Dictionary:
	var out := {}
	for pair in minimal_pairs:
		for f in pair:
			for tok in tokens(str(f)):
				out[tok] = true
	return out


static func has_negation(text: String) -> bool:
	for tok in tokens(text):
		if tok in NEGATION:
			return true
	return false
