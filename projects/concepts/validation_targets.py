"""Independent conditional truncation examples for validation."""
from typing import Callable

from .challenge_targets import _variant
from .domains import Case


def _camel_transition(text: str) -> bool:
    return any(a.islower() and b.isupper() for a, b in zip(text, text[1:]))


TARGETS: dict[str, Callable[[Case], str]] = {
    "initial_digit": _variant(lambda s: s[0].isdecimal()),
    "terminal_bang": _variant(lambda s: s.endswith("!")),
    "camel_transition": _variant(_camel_transition),
    "parenthesized": _variant(lambda s: s.startswith("(") and s.endswith(")")),
    "dotted_mail_domain": _variant(lambda s: "." in s.partition("@")[2]),
    "matching_ends": _variant(lambda s: s[:3] == s[-3:]),
}


WITNESSES: dict[str, Case] = {
    "initial_digit": ("7 days left",),
    "terminal_bang": ("all aboard!",),
    "camel_transition": ("summerCloud",),
    "parenthesized": ("(archived)",),
    "dotted_mail_domain": ("rowan@example.io",),
    "matching_ends": ("red green red",),
}
