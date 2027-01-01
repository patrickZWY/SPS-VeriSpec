"""Fixed metamorphic probes. Each predicate compares two runs of one program."""
from __future__ import annotations

from dataclasses import dataclass
from operator import eq
from typing import Callable

from .domains import Case


@dataclass(frozen=True)
class Relation:
    name: str
    source: Case
    followup: Case
    holds: Callable[[object, object], bool]

    def check(self, run: Callable[[Case], object]) -> bool:
        return self.holds(run(self.source), run(self.followup))


# The predicates apply to the specific pairs below. For example, reversing a
# sequence need not reverse the registry if the sequence contains duplicates.
RELATIONS: dict[str, tuple[Relation, ...]] = {
    "register": (
        Relation("case_update", ("Maël", "Nora"), ("Maël", "Nora", "MAËL"),
                 lambda a, b: bool(a) and b == (a[0].upper(), *a[1:])),
        Relation("reverse_distinct", ("Vesper", "Arlo"), ("Arlo", "Vesper"),
                 lambda a, b: b == a[::-1]),
        Relation("rename_distinct", ("riverbank", "meadow"), ("riverbank", "riverside"),
                 lambda a, b: len(b) == len(a)),
    ),
    "clip": (
        Relation("outer_padding", ("twig",), ("  twig\t",), eq),
        Relation("double_space", ("m n",), ("m  n",),
                 lambda a, b: b == a.replace(" ", "  ")),
        Relation("long_suffix", ("AuroraBorealis",), ("AuroraAustralis",), eq),
    ),
    "serialize": (
        Relation("blank_tags", ("fir", "oak"), ("  fir ", "  ", "oak\t"), eq),
        Relation("repeat_sequence", ("elm", "ash"), ("elm", "ash", "elm", "ash"),
                 lambda a, b: b == a + "," + a),
        Relation("embedded_comma", ("seafoam", "clay"), ("sea,foam", "clay"),
                 lambda a, b: b.count(",") == a.count(",")),
    ),
}
