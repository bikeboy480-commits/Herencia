# Acceptance criteria for deferred checks

Checks requested in ChatGPT's section 12 that need runtime systems. Each system is not done until its criteria pass.

| System | Criterion |
|---|---|
| Runtime matcher (LearnerModel input) | Reproduces `normalize.py` exactly and passes every pack's `match_tests`, including `unclear` cases once fuzzy matching exists. Fuzzy matching never reverses meaning: negation and minimal-pair cases stay distinct. |
| EncounterRunner | Supports deterministic encounter outcome test cases (scripted command and intent sequences with expected outcome IDs and meter values) run headless. |
| EncounterRunner + validator | Reports objectives reachable by only one response path, so authors can confirm multiple valid paths where intended. |
| Validator (condition analysis) | Flags conditions that can never become true and content gated only by them (dialogue nodes, quest stages, guide parts, outcomes). |
| Audio pipeline | Transcript alignment data per audio file, validated against the line or formulation it voices. Format chosen with the audio pipeline. |
| SaveSystem | Separate save namespaces per classification; canonical saves never load noncanonical or test_only content. Saves store IDs plus pack versions and apply `migrations` on load. Reloading or revisiting never reapplies a `grant`. Covered by `game/tests/test_save_system.gd` (T-11a). |
| Godot CI | Headless Godot runs import, content load and the above tests in CI. |
