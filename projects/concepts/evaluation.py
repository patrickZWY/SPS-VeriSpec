"""Private evaluation side. Only ask() is used while building a suite."""
from __future__ import annotations

from .domains import Case

FAULTS = {
    "register": ("left", "right", "ascii", "hyphen", "spaces", "prefix4", "suffix4",
                 "blank", "move", "sort_values"),
    "clip": ("left", "right", "tabs", "line", "bytes", "early", "late",
             "short_prefix", "no_marker", "one_dot"),
    "serialize": ("left", "right", "whitespace", "first_comma", "first_percent",
                  "reverse_escape", "lower_hex", "line", "lowercase", "extra_delimiter"),
}


def register(names, fault):
    users = {}
    for name in names:
        k = name.strip()
        if fault == "left":
            k = name.lstrip()
        if fault == "right":
            k = name.rstrip()
        if fault == "ascii":
            k = "".join(c.lower() if c.isascii() else c for c in k)
        else:
            k = k.lower()
        if fault == "hyphen":
            k = k.replace("-", "")
        if fault == "spaces":
            k = k.replace(" ", "")
        if fault == "prefix4":
            k = k[:4]
        if fault == "suffix4":
            k = k[-4:]
        if fault == "blank" and not k:
            continue
        if fault == "move":
            users.pop(k, None)
        users[k] = name
    if fault == "sort_values":
        return tuple(sorted(users.values()))
    return tuple(users.values())


def clip(case, fault):
    raw, = case
    text = raw.strip()
    if fault == "left":
        text = raw.lstrip()
    if fault == "right":
        text = raw.rstrip()
    if fault == "tabs":
        text = text.replace("\t", " ")
    if fault == "line":
        text = text.split("\n")[0]
    length = len(text.encode()) if fault == "bytes" else len(text)
    limit = {"early": 6, "late": 10}.get(fault, 8)
    if length <= limit:
        return text
    prefix = text[:4] if fault == "short_prefix" else text[:5]
    return prefix + {"no_marker": "", "one_dot": "."}.get(fault, "...")


def serialize(tags, fault):
    result = []
    for raw in tags:
        t = raw.strip()
        if fault == "left":
            t = raw.lstrip()
        if fault == "right":
            t = raw.rstrip()
        if not t and not (fault == "whitespace" and raw):
            continue
        if fault == "line":
            t = t.split("\n")[0]
        if fault == "lowercase":
            t = t.lower()
        if fault == "reverse_escape":
            t = t.replace(",", "%2C").replace("%", "%25")
        else:
            t = t.replace("%", "%25", 1 if fault == "first_percent" else -1)
            marker = "%2c" if fault == "lower_hex" else "%2C"
            t = t.replace(",", marker, 1 if fault == "first_comma" else -1)
        result.append(t)
    return (",," if fault == "extra_delimiter" else ",").join(result)


TARGETS = {"register": register, "clip": clip, "serialize": serialize}


def ask(name: str, case: Case):
    return TARGETS[name](case, None)


def detected(name: str, suite: list[tuple[Case, object]]) -> list[str]:
    return [f for f in FAULTS[name]
            if any(TARGETS[name](x, f) != expected for x, expected in suite)]
