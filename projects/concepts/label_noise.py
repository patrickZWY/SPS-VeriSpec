"""Compare clean labels, one targeted mistake, and a consistently faulty teacher."""
from __future__ import annotations

from .bootstrap import audit_errors, learn, plan_id, replay, sample
from .domains import domains
from .evaluation import ask


# A representable mistake: shorten strings of length >= 8 instead of > 8.
EARLY_CLIP = (1, 1, 0)


def _trial(clip, data, seed, arm):
    mistakes = 0

    def teacher(x):
        nonlocal mistakes
        truth = ask(clip.name, x)
        # Switch back only after the first disagreement, even if several
        # queries have already received identical answers from both sources.
        if arm == "clean" or (arm == "once" and mistakes):
            return truth
        answer = clip.trace(x, EARLY_CLIP)[-1]
        mistakes += int(answer != truth)
        return answer

    status, plan, steps = learn(clip, data, teacher)
    return {
        "seed": seed, "arm": arm, "mistakes": mistakes, "status": status,
        "plan": plan_id(plan),
        "audit_errors": audit_errors(clip, plan) if plan is not None else "",
        "replay": "stopped" if status == "empty" else replay(clip, steps),
    }


def label_noise(seeds: int) -> list[dict]:
    """Pair arms by input pool. Each selector still chooses its own queries."""
    clip = next(d for d in domains() if d.name == "clip")
    rows = []
    for seed in range(seeds):
        data = sample(clip, seed)
        for arm in ("clean", "once", "self"):
            rows.append(_trial(clip, data, seed, arm))
    return rows
