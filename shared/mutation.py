"""Mutation data, token replacement and suite reporting for both drivers."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Mutant:
    id: str
    module_name: str
    qualified_name: str
    relative_path: str
    line: int
    operator: str
    original: str
    replacement: str
    reason: str


def apply_mutant(project_root: Path, mutant: Mutant) -> None:
    path = project_root / mutant.relative_path
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    index = mutant.line - 1
    original_line = lines[index]
    if mutant.operator == "operator_replace":
        if mutant.original not in original_line:
            raise ValueError(f"Cannot find operator {mutant.original!r} in {path}:{mutant.line}")
        lines[index] = original_line.replace(mutant.original, mutant.replacement, 1)
    else:
        pattern = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(mutant.original)}(?![A-Za-z0-9_])")
        changed = pattern.sub(mutant.replacement, original_line, count=1)
        if changed == original_line:
            raise ValueError(f"Cannot find token {mutant.original!r} in {path}:{mutant.line}")
        lines[index] = changed
    path.write_text("".join(lines), encoding="utf-8")


def score(results: list[dict[str, object]], suite: str) -> tuple[int, int, float]:
    total = len(results)
    killed = sum(1 for result in results if result[suite]["killed"])  # type: ignore[index]
    percent = 0.0 if total == 0 else (killed / total) * 100
    return killed, total, percent


def write_reports(markdown_path: Path, json_path: Path, results: list[dict[str, object]]) -> None:
    target_score = score(results, "target")
    generated_score = score(results, "generated")
    combined_score = score(results, "combined")
    generated_only = [
        result for result in results
        if result["generated"]["killed"] and not result["target"]["killed"]  # type: ignore[index]
    ]
    survived = [
        result for result in results
        if not result["combined"]["killed"]  # type: ignore[index]
    ]

    lines = [
        "# SPS-VeriSpec Mutation Evaluation",
        "",
        "## Mutation Score",
        "",
        "| Suite | Killed | Total | Score |",
        "| --- | ---: | ---: | ---: |",
        f"| Handwritten target tests | {target_score[0]} | {target_score[1]} | {target_score[2]:.1f}% |",
        f"| Generated tests | {generated_score[0]} | {generated_score[1]} | {generated_score[2]:.1f}% |",
        f"| Combined | {combined_score[0]} | {combined_score[1]} | {combined_score[2]:.1f}% |",
        "",
        f"- Mutants killed by generated tests but not handwritten tests: {len(generated_only)}",
        f"- Mutants surviving the combined suite: {len(survived)}",
        "",
        "## Mutants",
        "",
        "| ID | Location | Mutation | Reason | Handwritten | Generated | Combined |",
        "| --- | --- | --- | --- | ---: | ---: | ---: |",
    ]
    for result in results:
        mutant = result["mutant"]  # type: ignore[assignment]
        assert isinstance(mutant, dict)
        location = f"{mutant['relative_path']}:{mutant['line']}"
        mutation = f"`{mutant['original']}` -> `{mutant['replacement']}`"
        lines.append(
            "| {id} | `{location}` | {mutation} | {reason} | {target} | {generated} | {combined} |".format(
                id=mutant["id"],
                location=location,
                mutation=mutation,
                reason=mutant["reason"],
                target="killed" if result["target"]["killed"] else "survived",  # type: ignore[index]
                generated="killed" if result["generated"]["killed"] else "survived",  # type: ignore[index]
                combined="killed" if result["combined"]["killed"] else "survived",  # type: ignore[index]
            )
        )
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text("\n".join(lines), encoding="utf-8")

    payload = {
        "scores": {
            "target": {"killed": target_score[0], "total": target_score[1], "percent": target_score[2]},
            "generated": {"killed": generated_score[0], "total": generated_score[1], "percent": generated_score[2]},
            "combined": {"killed": combined_score[0], "total": combined_score[1], "percent": combined_score[2]},
            "generated_only_kills": len(generated_only),
            "survived_combined": len(survived),
        },
        "results": results,
    }
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
