"""Conditional versions of middle33 and private witnesses for offline scoring."""
from typing import Callable

from .domains import Case


def _variant(condition: Callable[[str], bool]) -> Callable[[Case], str]:
    def run(case: Case) -> str:
        text = case[0].strip()
        if len(text) <= 8:
            return text
        marker = "!!" if condition(text) else ".."
        return text[:3] + marker + text[-3:]

    return run


TARGETS: dict[str, Callable[[Case], str]] = {
    "multiline": _variant(lambda text: "\n" in text),
    "double_space": _variant(lambda text: "  " in text),
    "non_ascii": _variant(lambda text: not text.isascii()),
    "uppercase": _variant(str.isupper),
    "hidden_digit": _variant(lambda text: any(c.isdecimal() for c in text[3:-3])),
    "path": _variant(lambda text: "/" in text),
    "quoted": _variant(lambda text: text[0] == text[-1] == '"'),
    "over_sixteen": _variant(lambda text: len(text) > 16),
}


WITNESSES: dict[str, Case] = {
    "multiline": ("north\nsouth",),
    "double_space": ("blue  spruce",),
    "non_ascii": ("café terrace",),
    "uppercase": ("WILDFLOWER",),
    "hidden_digit": ("order7pending",),
    "path": ("inbox/drafts",),
    "quoted": ('"sea glass"',),
    "over_sixteen": ("a very long message",),
}
