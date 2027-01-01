"""Infer prefix, literal and suffix combinations from one string example."""
from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Splice:
    head: int
    literal: str
    tail: int

    def __call__(self, s: str) -> str:
        return s[:self.head] + self.literal + (s[-self.tail:] if self.tail else "")


def infer_splices(text: str, output: str) -> tuple[Splice, ...]:
    """Return all splices whose retained ends are disjoint on both strings."""
    limit = min(len(text), len(output))
    prefix = suffix = 0
    while prefix < limit and text[prefix] == output[prefix]:
        prefix += 1
    while suffix < limit and text[-1 - suffix] == output[-1 - suffix]:
        suffix += 1

    # Each feasible pair fixes a unique literal, including the empty gap.
    return tuple(sorted(
        Splice(head, output[head:len(output) - tail], tail)
        for head in range(prefix + 1)
        for tail in range(min(suffix, limit - head) + 1)
    ))
