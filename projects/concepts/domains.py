"""Public search space. A plan picks one operation at each of three stages.

The target, reviewed answers and fault implementations live outside this module.
All intermediate values are immutable. No strategy gets target execution traces.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Callable

Case = tuple[str, ...]
Plan = tuple[int, int, int]
PLANS = tuple(product(range(3), repeat=3))


@dataclass(frozen=True)
class Domain:
    name: str
    initial: Case
    pool: tuple[Case, ...]
    stages: tuple[Callable, Callable, Callable]

    def trace(self, x: Case, plan: Plan) -> tuple:
        values = [x]
        for stage, option in zip(self.stages, plan):
            values.append(stage(values[-1], option))
        return tuple(values)


def prepare(x, option):
    s, = x
    return (s, s.strip(), " ".join(s.split()))[option]


def guard(s, option):
    return s, (len(s) > 8, len(s) >= 8, len(s) > 9)[option]


def shorten(state, option):
    s, exceeds = state
    if not exceeds:
        return s
    return (s[:5] + "...", s[:8], "..." + s[-5:])[option]


def normalize(names, option):
    fn = (str.strip, lambda s: s.strip().lower(), lambda s: s.strip().casefold())[option]
    return tuple((fn(s), s) for s in names)


def key(rows, option):
    return tuple(((k, k[:5], k[-5:])[option], s) for k, s in rows)


def store(rows, option):
    records = {}
    for k, s in rows:
        if option != 1 or k not in records:
            records[k] = s
    if option == 2:
        return tuple(records[k] for k in sorted(records))
    return tuple(records.values())


def select(tags, option):
    if option == 0:
        return tuple(t.strip() for t in tags if t.strip())
    if option == 1:
        return tuple(t for t in tags if t)
    return tags


def escape(tags, option):
    if option == 0:
        return tuple(t.replace("%", "%25").replace(",", "%2C") for t in tags)
    if option == 1:
        return tuple(t.replace(",", "%2C") for t in tags)
    return tags


def join(tags, option):
    return ",".join((tags, sorted(tags), dict.fromkeys(tags))[option])


def domains() -> tuple[Domain, ...]:
    clips = [(s,) for n in range(13) for s in (
        "a" * n, "abcdefghijklm"[:n], " " + "Ab" * (n // 2) + " ",
        "é" + "b" * n, "a  " + "x" * n, "ab\t" + "z" * n,
        "x" * n + "\n", "." * n, "a\nb" + "y" * n, "A" * n + "!",
    )]
    names = []
    for a, b in [
        ("Alexander", "Alexandra"), ("abcdef", "zbcdef"), ("Straße", "STRASSE"),
        ("Alice", "ALICE"), (" Alice ", "alice"), ("alice ", "alice"),
        ("bob", "Amy"), ("ß", "ss"), ("ABCDEF", "abcdeg"), ("", " "),
        ("foo bar", "foobar"), ("résumé", "RÉSUMÉ"), (" aa", "aa"),
        ("x1234", "x12345"), ("a-b", "ab"), ("A", "a"), ("x1234", "y1234"),
    ]:
        names.extend([(a, b), (b, a), (a, b, "zoe"), ("zed", a, b),
                      (a, "bob", b), (b, "amy", a), (a, b, a)])
    tags = [(), ("",), ("  ",)]
    for t in ("a", "z", " a ", "", "  ", "a,b", "b,", "%", "%2C",
              "à", "a\nb", "red", "a%b,c", "Z", "\t", "x,y,z", "%a%b"):
        tags.extend([(t,), (t, "a"), ("z", t), (t, t), ("z", t, "a"),
                     ("", t, ""), (t, "b", t), (t, "a", "%")])

    def build(name, initial, cases, stages):
        return Domain(name, initial, tuple(sorted(set(cases) - {initial})), stages)

    return (
        build("register", ("alice",), names, (normalize, key, store)),
        build("clip", ("cat",), clips, (prepare, guard, shorten)),
        build("serialize", ("red",), tags, (select, escape, join)),
    )
