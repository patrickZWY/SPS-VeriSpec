"""Stage 2. Propose one string operation from frozen examples via a local LLM.

Run only after open_world. Model output is parsed as data, never executed.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import time
from collections import Counter
from itertools import product
from pathlib import Path

from shared.llm import http_json

from .discovery import OPS, candidates, consistent, incomplete
from .domains import domains
from .open_world import propose

MODEL = "qwen2.5-coder-0.5b-instruct-q4_k_m"
CONTEXT = {
    "register": "The output lists registered names. Infer the string function on each "
                "name s used to derive a dictionary key. Equal keys collide. "
                "The other stages may shorten keys or change storage order.",
    "clip": "Infer the string function on text s ONLY on the branch where the text "
            "is too long. Other stages handle whitespace and the length condition.",
    "serialize": "Infer the escaping function on ONE tag s before joining tags with "
                 "commas. Other stages handle filtering, whitespace and ordering.",
}


def messages(row):
    evidence = "\n".join(json.dumps(x, ensure_ascii=False) + " -> " +
                         json.dumps(y, ensure_ascii=False) for x, y in row["examples"])
    return [
        {"role": "system", "content": "Infer the missing operation. Answer with just one Python "
         "string expression using variable s. No function definition, no explanation."},
        {"role": "user", "content": CONTEXT[row["domain"]] + "\n"
         "Use at most two operations: s.strip(), s.lower(), s.upper(), s.casefold(), "
         "s[:N], s + 'text', s.replace('old','new'). You may combine operations. "
         "Infer any needed constants from the examples.\n"
         "Observed whole program inputs -> outputs:\n" + evidence + "\nExpression:"},
    ]


def parse_expression(raw):
    """Lower a tiny expression grammar to bounded data-only operations."""
    if not isinstance(raw, str) or len(raw) > 512:
        raise ValueError("invalid response size")
    source = raw.strip()
    if source.startswith("```") and source.endswith("```"):
        source = "\n".join(source.splitlines()[1:-1])
    source = source.strip("` \n")
    if source.startswith("return "):
        source = source[7:]

    def literal(node):
        if isinstance(node, ast.Constant) and type(node.value) is str and 1 <= len(node.value) <= 8:
            return node.value
        raise ValueError("expected short literal")

    def walk(node, depth=0):
        if isinstance(node, ast.Name) and node.id == "s":
            return ()
        if depth >= 2:
            raise ValueError("too many operations")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and not node.keywords:
            method = node.func.attr
            if method in {"lower", "strip", "upper", "casefold"} and not node.args:
                return walk(node.func.value, depth + 1) + (method,)
            if method == "replace" and len(node.args) == 2:
                return walk(node.func.value, depth + 1) + (("replace", *map(literal, node.args)),)
        if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Slice):
            sl = node.slice
            if sl.lower is None and sl.step is None and isinstance(sl.upper, ast.Constant):
                n = sl.upper.value
                if type(n) is int and 1 <= n <= 128:
                    return walk(node.value, depth + 1) + (("take", n),)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return walk(node.left, depth + 1) + (("append", literal(node.right)),)
        raise ValueError("unsupported syntax")

    return walk(ast.parse(source, mode="eval").body) or ("identity",)


def infer(prompt, model, port):
    result = http_json(f"http://127.0.0.1:{port}/v1/chat/completions",
                       {"model": model, "messages": prompt, "temperature": 0,
                        "max_tokens": 64, "seed": 42}, 30)
    return result["choices"][0]["message"]["content"]


def trial(row, domain, raw):
    try:
        chain = parse_expression(raw)
    except (ValueError, SyntaxError, RecursionError):
        return {"status": "invalid"}
    status, matches = propose(domain, row, [chain])
    return {"status": status, "chain": chain, "consistent_plans": len(matches)}


def fingerprint(prompt):
    return hashlib.sha256(json.dumps(prompt, ensure_ascii=False).encode()).hexdigest()


def frozen(path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    for r in rows:
        if r["regime"] != "transfer" or r["strategy"] != "flat_hybrid":
            continue
        r["examples"] = [(tuple(x), tuple(y) if isinstance(y, list) else y)
                         for x, y in r["examples"]]
        yield r


def needs_model(domain, row):
    """Optional post-hoc cost control. Never consult audit labels to route."""
    if row["gap"] is None:
        return False
    space = candidates(domain.name, product(OPS, repeat=2))
    return len(consistent(incomplete(domain, row["regime"]), space, row["examples"])) != 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--port", type=int, default=18763)
    parser.add_argument("--gated", action="store_true", help="Skip cases with one consistent broad-library plan.")
    parser.add_argument("--replay", type=Path, help="Use recorded responses without network access.")
    args = parser.parse_args()
    tasks = {d.name: d for d in domains()}
    responses = {}
    if args.replay:
        responses = {(r["domain"], r["seed"]): r
                     for r in json.loads(args.replay.read_text(encoding="utf-8"))}
    results = []
    for row in frozen(args.input):
        name, seed = row["domain"], row["seed"]
        item = {"domain": name, "seed": seed, "wide": row["wide_status"]}
        if row["gap"] is None:
            item["status"] = "no_gap"
        elif args.gated and not needs_model(tasks[name], row):
            item["status"] = "skipped"
        else:
            prompt = messages(row)
            if args.replay:
                saved = responses[name, seed]
                if saved["prompt_sha256"] != fingerprint(prompt):
                    raise ValueError("Recorded evidence does not match")
                raw, elapsed, model = saved["raw"], saved["ms"], saved["model"]
            else:
                start = time.perf_counter()
                raw = infer(prompt, args.model, args.port)
                elapsed = round((time.perf_counter() - start) * 1000)
                model = args.model
            item.update(prompt_sha256=fingerprint(prompt), raw=raw, ms=elapsed, model=model)
            item.update(trial(row, tasks[name], raw))
        # Trust one consistent proposal only as a prediction. Audit labels
        # measure this policy afterwards and are never an input to the choice.
        item["combined"] = (item["status"] if item.get("consistent_plans") == 1
                            else item["wide"])
        results.append(item)
    for key in ("wide", "status", "combined"):
        print(key, dict(Counter(r[key] for r in results)))
    print("calls", sum("raw" in r for r in results), "recorded ms", sum(r.get("ms", 0) for r in results))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
