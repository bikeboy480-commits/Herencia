"""JSON Schema validation with spoiler-safe error messages.

jsonschema's own messages embed the offending instance value, which may be content
text. This module never uses error.message; it rebuilds messages from the schema side.
"""
from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from .model import Local

BASE = "https://herencia.invalid/schemas/"

KIND_SCHEMAS = {
    "manifest": "pack-manifest.schema.json",
    "state": "state.schema.json",
    "characters": "characters.schema.json",
    "strings": "strings.schema.json",
    "dialogue": "dialogue.schema.json",
    "lexicon": "lexicon.schema.json",
    "encounters": "encounters.schema.json",
    "field_guide": "field-guide.schema.json",
    "quests": "quests.schema.json",
    "match_tests": "match-tests.schema.json",
    "sprites": "sprites.schema.json",
    "tilesets": "tilesets.schema.json",
    "maps": "maps.schema.json",
    "world": "world.schema.json",
    "curriculum": "curriculum.schema.json",
    "checkpoints": "checkpoints.schema.json",
    "world_plan": "world-plan.schema.json",
    "painted": "painted.schema.json",
    "routines": "routines.schema.json",
}


class SchemaSet:
    def __init__(self, schema_dir: Path):
        self.dir = schema_dir
        resources = []
        self.schemas = {}
        for path in sorted(schema_dir.glob("*.schema.json")):
            contents = json.loads(path.read_text(encoding="utf-8"))
            contents["$id"] = BASE + path.name
            self.schemas[path.name] = contents
            resources.append((BASE + path.name, Resource.from_contents(contents, default_specification=DRAFT202012)))
        missing = [n for n in KIND_SCHEMAS.values() if n not in self.schemas]
        if missing:
            raise FileNotFoundError("missing schema files: " + ", ".join(missing))
        self.registry = Registry().with_resources(resources)
        self.validators = {
            kind: Draft202012Validator(self.schemas[name], registry=self.registry)
            for kind, name in KIND_SCHEMAS.items()
        }
        self.property_names = _collect_property_names(self.schemas.values())

    def errors(self, kind: str, instance):
        """Yield (json_pointer_parts, template, args) for each leaf error."""
        validator = self.validators[kind]
        seen = set()
        for err in sorted(validator.iter_errors(instance), key=lambda e: list(map(str, e.absolute_path))):
            for leaf in _leaves(err):
                path = list(leaf.absolute_path)
                template, args = describe(leaf)
                key = (tuple(map(str, path)), template, tuple(sorted(map(str, args.items()))))
                if key in seen:
                    continue
                seen.add(key)
                yield path, template, args


def _leaves(err):
    if err.context:
        for sub in err.context:
            yield from _leaves(sub)
    else:
        yield err


def _collect_property_names(schemas) -> frozenset[str]:
    names = set()

    def walk(node):
        if isinstance(node, dict):
            props = node.get("properties")
            if isinstance(props, dict):
                names.update(props)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    for s in schemas:
        walk(s)
    return frozenset(names)


def describe(err) -> tuple[str, dict]:
    v = err.validator
    val = err.validator_value
    inst = err.instance
    if v == "required":
        missing = [p for p in val if not (isinstance(inst, dict) and p in inst)]
        return "missing required property: {props}", {"props": ", ".join(missing)}
    if v == "additionalProperties":
        allowed = set(err.schema.get("properties", {}))
        extra = sorted(k for k in inst if k not in allowed) if isinstance(inst, dict) else []
        return "unknown property: {prop}", {"prop": Local(", ".join(extra))}
    if v == "type":
        return "wrong type, expected {expected}", {"expected": str(val)}
    if v == "enum":
        return "value not allowed, expected one of: {allowed}", {"allowed": ", ".join(map(str, val))}
    if v == "const":
        return "value must be {expected}", {"expected": json.dumps(val)}
    if v == "pattern":
        return "value does not match pattern {pattern}", {"pattern": val}
    if v == "propertyNames":
        return "key does not match the required pattern", {}
    if v in ("minItems", "maxItems", "minLength", "maxLength", "minimum", "maximum",
             "minProperties", "maxProperties"):
        return "violates {rule} = {limit}", {"rule": v, "limit": str(val)}
    if v == "uniqueItems":
        return "items must be unique", {}
    return "violates schema rule {rule}", {"rule": str(v)}
