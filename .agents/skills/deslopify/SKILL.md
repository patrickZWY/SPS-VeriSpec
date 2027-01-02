---
name: deslopify
description: Find simplifications in SPS-VeriSpec experiments, analysis pipelines, tests and replay tooling. Use for a read-only cleanup survey or to implement findings the user has selected.
---

# Deslopify

## Survey

For an open-ended request or another round, inspect without editing the tree or writing a report file. Use the requested revision, diff or working tree. Default to the current `HEAD` so the survey includes work on experiment branches. Read other revisions with Git without switching branches. For a PR, compare its head with the merge base.

Start with `README.md` and the relevant project guide. Unless given a scope, follow one workflow from its entry point through its consumers and tests, crossing into `shared/` where needed. Check recent changes, related PRs when available and prior review decisions before repeating a finding.

Ask what observable guarantee would disappear if a helper, branch or stored field went away. Look for state that can be derived once, conversions that cancel each other out, or a boundary that forces every caller to repeat a decision. Skip cosmetic churn. Similar implementations may be independent checks on each other.

- **Concepts** — Trace what the selector can see at each query. Keep held-out answers and mutant outcomes out of selection. Preserve seed pairing, tie order, label budgets and scoring denominators. A counterexample can refute a consensus without recovering the right rule.
- **Static analysis** — Follow one relation from Python AST facts through Soufflé to a generated assertion or a review candidate. Check column order and provenance before merging readers. Keep LLM proposals quarantined until human promotion.
- **Type checker** — Keep structural predictions independent of the Algorithm W oracle. Consult `projects/type_checker/METAMORPHIC_FINDINGS.md` before treating an unexpected result as a bug in the harness. Strict xfails can document defects in the subject under study.
- **Workbench and shared data** — Trace a recorded case from its producer through `shared/generated_tests/` to the displayed metrics. Preserve offline replay, local-only checks and the live target allowlist. Look for fixes in the producer or reader before proposing edits to recorded evidence.
- **Tests and mutation reports** — Ask which fault each assertion catches. Flag expectations computed by the same helper under test. Before calling two suites redundant, compare the individual mutants they kill in `shared/mutation.py` reports. Equal scores can hide different coverage.

Report in chat and stop. Give the short commit SHA, scope and any local changes included. Rank and number worthwhile findings so the user can select them. Separate internal cleanups, design changes and suspected bugs. For each, cite paths, line ranges, symbols and callers. Explain the cost, proposed change, effect on behavior or data formats, and a test or observation that would distinguish a correct change. Mark unverified claims. An empty list is fine.

## Implement selected findings

Apply only the items the user chose, retaining review constraints. Recheck each against the current tree and keep changes independently reviewable. For a bug, reproduce it with a focused regression test before fixing it.

Run the affected project's tests from the repository root, for example `python3 -m pytest -q projects/concepts/tests`. Include `shared/generated_tests/type_checker` for checker changes. Run `python3 -m pytest -q` for shared or cross-project changes. External sample suites require separate checkouts and runs.

Compare experiment traces and per-seed outcomes on identical inputs and budgets. For generator changes, write to a fresh temporary directory using the supported `--work-dir` or `--output-dir` option and compare with recorded artifacts. Avoid overwriting checked-in results during verification. Report changes, checks, differences and skipped integrations.
