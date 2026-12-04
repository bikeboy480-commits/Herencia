"""Spanish matching normalization (reference implementation for the runtime).

Rules: case-insensitive, punctuation ignored, whitespace collapsed, accents ignored
except on tokens listed in minimal pairs. The tilde on n (ñ) is never removed.
"""
from __future__ import annotations

import re
import unicodedata

_PUNCT = re.compile(r"[¿?¡!.,;:\"'()«»…“”‘’\-]")
_COMBINING_TILDE = "̃"
NEGATION_TOKENS = frozenset({"no", "nunca", "jamás", "jamas", "tampoco", "ni"})


def strip_accents(token: str) -> str:
    out = []
    for ch in unicodedata.normalize("NFD", token):
        if unicodedata.combining(ch):
            if ch == _COMBINING_TILDE and out and out[-1] in "nN":
                out.append(ch)
            continue
        out.append(ch)
    return unicodedata.normalize("NFC", "".join(out))


def tokens(text: str) -> list[str]:
    t = unicodedata.normalize("NFC", text).casefold()
    return _PUNCT.sub(" ", t).split()


def normalize(text: str, protected: frozenset[str] = frozenset()) -> str:
    return " ".join(tok if tok in protected else strip_accents(tok) for tok in tokens(text))


def protected_forms(minimal_pairs) -> frozenset[str]:
    forms = set()
    for pair in minimal_pairs:
        for f in pair:
            forms.update(tokens(f))
    return frozenset(forms)


def has_negation(text: str) -> bool:
    return any(tok in NEGATION_TOKENS for tok in tokens(text))
