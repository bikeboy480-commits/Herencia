"""Issue model. Messages are templates; values are typed so reports can redact them.

Content strings (display text, Spanish surface forms) are never passed into an Issue.
"""
from __future__ import annotations

from dataclasses import dataclass, field


class Id(str):
    """A namespaced content ID. Redacted when it belongs to a sealed pack."""


class Local(str):
    """A local ID or author-chosen key. Redacted when the owning pack is sealed."""


ERROR = "error"
WARNING = "warning"


@dataclass
class Issue:
    severity: str
    code: str
    pack: str | None
    file: str | None
    pointer: str
    obj_id: str | None
    template: str
    args: dict = field(default_factory=dict)


def pointer(*parts) -> str:
    out = ""
    for p in parts:
        out += "/" + str(p).replace("~", "~0").replace("/", "~1")
    return out
