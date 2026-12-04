# Changelog

Format follows Keep a Changelog. Versions refer to the schema and tooling set.

## [Unreleased]

### Added
- Repository skeleton, project documents and Godot project placeholder.
- Pack manifest schema and pack format reference.
- JSON Schemas (v0.1) for state, characters, strings, dialogue, lexicon, encounters, Field Guide and quests.
- Section 12 support: manifest `classification` and `visibility`, dialogue fragments and `call` nodes, optional hints, line variants, audio refs, `match_tests` run by the validator.
- Pueblo de Pruebas sample pack (noncanonical): shop dialogue with intent input and clarification fragment, neighbor quest, spoken and nonverbal encounters, two Field Guide entries, 25 formulations, 16 match tests.
- Encounter responses can `resolve` to a named outcome; outcome `when` is optional for such outcomes.
- Standalone Python validator with spoiler-safe text and JSON reports, sealed-pack redaction, tests and CI.
