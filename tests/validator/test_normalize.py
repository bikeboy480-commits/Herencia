from herencia_validator import normalize as n
from herencia_validator import semver


def test_accents_and_punctuation_are_ignored():
    assert n.normalize("¿Cómo estás?") == n.normalize("como estas")


def test_enye_is_strict():
    assert n.normalize("año") != n.normalize("ano")
    assert n.normalize("AÑO") == "año"


def test_protected_minimal_pairs_keep_accents():
    protected = n.protected_forms([["si", "sí"], ["tu", "tú"]])
    assert n.normalize("Sí", protected) != n.normalize("si", protected)
    assert n.normalize("Tú", protected) == "tú"
    assert n.normalize("canción", protected) == "cancion"


def test_negation_detection():
    assert n.has_negation("No quiero")
    assert n.has_negation("nunca")
    assert not n.has_negation("Noche buena")


def test_semver():
    assert semver.satisfies("0.1.5", ">=0.1.0 <0.2.0")
    assert not semver.satisfies("0.2.0", ">=0.1.0 <0.2.0")
    assert semver.satisfies("1.0.0", "1.0.0")
