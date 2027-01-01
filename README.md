# SPS-VeriSpec

This repository contains four Python projects exploring how to discover program
properties, generate tests and evaluate the results. Run all commands from the
repository root. Each project keeps its code, documentation and tests together.

| Project | Purpose | Start here |
| --- | --- | --- |
| [Concept evolution](projects/concepts/README.md) | Current work on choosing tests, recovering missing operations and validating LLM proposals | [Discovery and replay](projects/concepts/DISCOVERY.md) · [Bootstrapping from faulty programs](projects/concepts/BOOTSTRAP.md) |
| [Static analysis](projects/static_analysis/README.md) | Extract Python AST facts, apply Soufflé rules and generate pytest suites | [Workflow](projects/static_analysis/docs/workflow.md) |
| [Type checker](projects/type_checker/README.md) | Compose expressions and check metamorphic properties of a Hindley–Milner type checker | [Findings](projects/type_checker/METAMORPHIC_FINDINGS.md) |
| [Workbench](projects/workbench/README.md) | Browse recorded results or run allowlisted local targets | [Demo setup](projects/workbench/README.md) |

## Local setup

Use Python 3.12 and install the test dependencies in a virtual environment.
Install the `souffle` executable separately for the Datalog pipelines.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements-test.txt
python3 -m pytest -q
```

The default suite includes all four projects and the self-contained generated
type-checker suite. Optional integrations skip when their prerequisites are
absent. Tests for the three external sample projects run separately against
their own checkouts and dependencies.

## Run a project

```bash
# Compare test selectors and write scratch outputs outside the checked-in data.
python3 -m projects.concepts.run --seeds 60 --paired /tmp/concepts.csv
python3 -m projects.concepts.open_world --output /tmp/open.json
python3 -m projects.concepts.model_discovery --input /tmp/open.json \
  --replay projects/concepts/results/qwen-3b.json --output /tmp/replay.json

# Measure error amplification and recovery across three generations.
python3 -m projects.concepts.bootstrap_eval --seeds 60 --output-dir /tmp/sps-bootstrap

# Analyze an external Python project.
python3 -m projects.static_analysis.tools.evaluate_pipeline \
  --target-project /path/to/project --project-name sample --work-dir /tmp/sps-eval

# Evaluate the type-checker policy.
python3 -m projects.type_checker.policy_eval

# Start the local workbench with recorded cases.
python3 -m pip install -r projects/workbench/requirements-demo.txt
bash projects/workbench/scripts/run_demo_agent.sh --port 8765
```

## Shared resources

Use [shared/](shared/README.md) for cross-project code and replay data. External
checkouts live under [shared/targets/](shared/targets/README.md) or in an existing
directory selected by `SPS_TARGETS_DIR`. The concept experiments keep their own
[paired scores and model responses](projects/concepts/results/) together.

| Previous entry | Current location |
| --- | --- |
| `tools/`, `souffle_static_analysis/`, `rule_layer/`, `docs/`, `validation_requirements/` | `projects/static_analysis/` with the same subdirectory names |
| `type_checker_case_study/` | `projects/type_checker/` |
| `experiments/concepts/` | `projects/concepts/` |
| `sps_agent/`, `scripts/`, `requirements-demo.txt` | `projects/workbench/` |
| `prototype_tests/` | Each project's `tests/` directory |
| `generated_tests/` | `shared/generated_tests/`, with the type-checker suite under `type_checker/` |
