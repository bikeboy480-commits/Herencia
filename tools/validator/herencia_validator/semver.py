from __future__ import annotations

import re

_CMP = re.compile(r"^(>=|<=|>|<|=)?(\d+)\.(\d+)\.(\d+)$")


def parse(v: str) -> tuple[int, int, int]:
    a, b, c = v.split(".")
    return int(a), int(b), int(c)


def satisfies(version: str, constraint: str) -> bool:
    v = parse(version)
    for part in constraint.split():
        m = _CMP.match(part)
        if not m:
            return False
        op = m.group(1) or "="
        target = (int(m.group(2)), int(m.group(3)), int(m.group(4)))
        ok = {
            ">=": v >= target, "<=": v <= target, ">": v > target,
            "<": v < target, "=": v == target,
        }[op]
        if not ok:
            return False
    return True
