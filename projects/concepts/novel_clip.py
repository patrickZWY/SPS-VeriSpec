"""Parameter extrapolation control beyond the fixed operation library."""
from __future__ import annotations

import argparse
import json
from itertools import product
from pathlib import Path

from .discovery import OPS
from .domains import domains
from .model_discovery import fingerprint, infer, messages, parse_expression
from .open_world import propose

TARGETS = [(6, "!!"), (4, " ..."), (7, "…")]
# One initial example, six shared probes. Include below, on and above the guard.
INPUTS = ("cat", "abcdefgh", "abcdefghi", "1234567890", "  hello  ", "Z  Z", "vwxyzABCD")
LARGE = "qwen2.5-coder-3b-instruct-q4_k_m"


def induce(examples):
    """Infer take(n) + marker using output suffixes. No access to true parameters."""
    suffixes = {y[i:] for _, y in examples for i in range(len(y)) if len(y) - i <= 8}
    for n in range(1, max(len(y) for _, y in examples) + 1):
        for marker in sorted(suffixes):
            yield (("take", n), ("append", marker))


def experiment(call):
    domain = next(d for d in domains() if d.name == "clip")
    results = []
    for width, suffix in TARGETS:
        def oracle(_, x):
            s = x[0].strip()
            return s if len(s) <= 8 else s[:width] + suffix

        examples = [((s,), oracle("clip", (s,))) for s in INPUTS]
        row = dict(domain="clip", regime="transfer", examples=examples)
        fixed, _ = propose(domain, row, product(OPS, repeat=2), oracle)
        induced, _ = propose(domain, row, induce(examples), oracle)
        prompt = messages(row)
        raw = call(prompt)
        try:
            chain = parse_expression(raw)
        except (ValueError, SyntaxError, RecursionError):
            status = "invalid"
        else:
            status, _ = propose(domain, row, [chain], oracle)
        results.append(dict(width=width, marker=suffix, fixed=fixed, induced=induced,
                            raw=raw, status=status, prompt_sha256=fingerprint(prompt)))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18763)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    if args.replay:
        saved = {r["prompt_sha256"]: r["raw"]
                 for r in json.loads(args.replay.read_text(encoding="utf-8"))}
        results = experiment(lambda prompt: saved[fingerprint(prompt)])
    else:
        results = experiment(lambda prompt: infer(prompt, LARGE, args.port))
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
