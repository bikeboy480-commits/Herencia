"""Reports must never contain content text, and sealed packs must be redacted."""
import json

from herencia_validator import report

SENTINEL = "ZQXSPOILERZQX"


def _poison(ws):
    """Put a sentinel in every content string, then break rules around those strings."""
    def strings(d):
        for k in d["strings"]:
            d["strings"][k] = SENTINEL + " texto"
    ws.edit("strings/es-MX.json", strings)
    ws.edit("strings/en.json", strings)

    def lex(d):
        d["units"][0]["lemma"] = SENTINEL
        d["intents"][0]["formulations"][0]["text"] = SENTINEL
        d["intents"][1]["formulations"][0]["text"] = SENTINEL          # ambiguity error
        d["intents"][2]["formulations"][0]["text"] = 12345             # type error
        d["intents"][3]["formulations"][0]["text"] = SENTINEL + " {x"  # slot or negation issues
        d["intents"][0]["formulations"][1]["slots"][0]["values"][0]["text"] = SENTINEL
        d["minimal_pairs"][0]["forms"] = [SENTINEL, "sí"]
    ws.edit("lexicon/lexicon.json", lex)
    ws.edit("match_tests/greetings.json", lambda d: d["cases"][0].update(input=SENTINEL))  # fails, input never shown

    def dlg(d):
        d["dialogues"][0]["nodes"][0]["text"] = SENTINEL           # pattern error on a text key field
        d["dialogues"][0]["nodes"][1][SENTINEL] = SENTINEL         # unknown property with sentinel value
    ws.edit("dialogue/dialogue.json", dlg)


def test_no_content_text_in_reports(ws):
    _poison(ws)
    result = ws.run()
    assert result.errors, "poisoned pack should produce errors"
    for redact in (True, False):
        text = report.to_text(result, redact) + report.to_json(result, redact)
        # The unknown property *name* is a key, shown only for unsealed packs; values never appear.
        assert text.count(SENTINEL) <= text.count("unknown property: " + SENTINEL)
        assert "texto" not in text


def test_sealed_pack_is_redacted(ws):
    ws.edit("manifest.json", lambda m: m.update(classification="canonical", visibility="sealed"))
    ws.edit("dialogue/dialogue.json", lambda d: d["dialogues"][0]["nodes"][1]["accept"][0].update(intent="tst.int.nope"))
    result = ws.run()
    assert result.errors
    out = report.to_text(result, redact=True) + report.to_json(result, redact=True)
    for leaked in ("tst_core", "tst.int.nope", "tst.dlg.a", "dialogue.json"):
        assert leaked not in out
    assert "sealed:" in out
    revealed = report.to_text(result, redact=False)
    assert "tst.int.nope" in revealed


def test_sealed_unknown_property_names_are_redacted(ws):
    ws.edit("manifest.json", lambda m: m.update(classification="canonical", visibility="sealed"))
    ws.edit("dialogue/dialogue.json", lambda d: d["dialogues"][0]["nodes"][1].update({SENTINEL: 1}))
    out = report.to_json(ws.run(), redact=True)
    assert SENTINEL not in out


def test_invalid_manifest_defaults_to_sealed(ws):
    ws.write("manifest.json", "{ broken")
    out = report.to_text(ws.run(), redact=True)
    assert "tst_core" not in out


def test_json_report_shape(ws):
    data = json.loads(report.to_json(ws.run(), redact=True))
    assert set(data) == {"validator_version", "schema_versions", "summary", "packs", "issues"}
    assert set(data["summary"]) == {"packs", "documents", "errors", "warnings", "palette"}
