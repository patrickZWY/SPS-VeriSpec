# Static analysis and test generation

Run the commands below from the [repository root](../../README.md).

SPS-VeriSpec is an experimental static-analysis and test-generation prototype
for Python projects. It extracts Python AST facts, runs Souffle Datalog rules
over those facts, and turns high-confidence derived relations into executable
pytest tests or quarantined review candidates.

The current system is deliberately conservative. The trusted path is static:
Python fact extraction, Souffle analysis, conservative test generation, and
validation. Optional LLM-assisted lanes exist, but they stay quarantined and do
not silently become trusted evidence.

## Current conclusion

The main result so far is that relation discovery and executable-oracle
generation have to be treated separately.

- The static Python-to-Datalog pipeline is useful for surfacing reviewable
  relations such as field flow, observable output slices, boundary behavior,
  protocol-order candidates, and dataclass conversion obligations.
- The most portable executable oracles today are runtime dataclass schema
  checks, constructor/default behavior, and generic conversion-profile tests.
- The current LLM-assisted rule-generation lane should be treated as
  experimental. Recent CutePetsBoston and bounded Transformers comparisons
  showed no semantic/test relation delta over the static rule set.
- Quarantined LLM oracle and invariant-mining lanes are more useful than the
  LLM rule lane, but they remain review inputs until a human promotes them.

## Quick Start

The preferred entry point is the orchestrated runner:

```bash
python3 projects/static_analysis/tools/evaluate_pipeline.py \
  --target-project /path/to/python-project \
  --project-name myproject \
  --work-dir /tmp/sps-myproject-eval
```

Optional lanes:

- `--with-static-metamorphic`
- `--with-invariants --invariant-spec /path/to/call-specs.json`
- `--with-plateau`
- `--skip-mutation`

This writes:

- `/tmp/sps-myproject-eval/pipeline_report.md`
- `/tmp/sps-myproject-eval/pipeline_report.json`

For the local visual demo workbench:

```bash
python3 -m pip install -r projects/workbench/requirements-demo.txt
python3 -m projects.workbench.sps_agent.server --host 127.0.0.1 --port 8765
```

The browser workbench serves checked-in replay cases by default and exposes only
allowlisted local runs through `POST /api/run`. See
[workbench instructions](../workbench/README.md).

Scheduled local runs can also enable a quarantined local-model semantic-assist
lane with `--with-plateau --with-local-llm-semantic-assist`, for example with a
Qwen model served by Ollama. The model writes proposal JSON for review and
validation; it does not promote tests into the trusted suite by itself.

If you want direct static-analysis output instead of the full orchestrated run:

```bash
python3 projects/static_analysis/tools/run_static_analysis.py /path/to/python-project \
  --engine souffle \
  --work-dir /tmp/sps-analysis-run
```

## Implemented pipeline

The current pipeline includes:

- Python AST fact extraction for dataclasses, functions, calls, field
  reads/writes, exceptions, overrides, literals, boundaries, and several
  common-AST surfaces.
- Souffle rule layers for schema, effect, deduction, test-target, semantic,
  interprocedural, slicing, abstract-state, typestate/protocol, and boundary
  relations.
- Conservative pytest generation for dataclass schema/default checks,
  conversion-profile checks, selected transform relations, helper boundaries,
  common-AST collection behavior, and some interprocedural observable slices.
- Validation, coverage, evaluation, mutation, semantic generator-coverage, and
  static-analysis metamorphic evaluation runners.
- Quarantined structured-output invariant mining and quarantined plateau/LLM
  candidate generation.

## Main tools

- `projects/static_analysis/tools/evaluate_pipeline.py`: orchestrated end-to-end runner.
- `projects/static_analysis/tools/run_static_analysis.py`: fact extraction plus Souffle analysis.
- `projects/static_analysis/tools/generate_pytest_from_properties.py`: conservative trusted test
  generation.
- `projects/static_analysis/tools/validate_generated_tests.py`: generated-suite validation and report.
- `projects/static_analysis/tools/evaluation_stats.py`: relation yield plus coverage summary.
- `projects/static_analysis/tools/generator_coverage.py`: discovered-vs-emitted semantic family
  coverage and strict-vs-weak family counts.
- `projects/static_analysis/tools/mutation_eval.py`: relation-guided mutation evaluation.
- `projects/static_analysis/tools/metamorphic_eval_static_analysis.py`: stability checks for selected
  derived relations under source/fact-preserving transforms.
- `projects/static_analysis/tools/mine_invariants.py`: quarantined structured-output invariant mining.
- `projects/static_analysis/tools/llm_candidate_generation.py`: quarantined plateau/LLM candidate lane.

## Benchmarks

The main case studies are:

- `CutePetsBoston`: original end-to-end target.
- `dacite`: dataclass-generalization target.
- bounded `transformers`: scale and dependency-stress target.
- `projects/type_checker/`: a separate progressive-composition case study
  where the same validated-composition idea found real bugs in a Hindley-Milner
  type checker.

## Repository map

- `projects/static_analysis/souffle_static_analysis/`: trusted static rule backend.
- `projects/static_analysis/rule_layer/`: experimental LLM rule lane (quarantined).
- `projects/static_analysis/tools/`: analysis, generation, validation, and evaluation tooling.
- `projects/static_analysis/tests/`: tests for the Python tooling.
- `projects/static_analysis/validation_requirements/`: target-specific disposable validation
  environments.
- `shared/generated_tests/`: generated artifacts from prior runs.
- `projects/type_checker/`: separate case study and its own README.
- `docs/`: all project documentation (see below).
- `shared/targets/CutePetsBoston/`, `shared/targets/dacite/`, `shared/targets/transformers/`: optional external target
  projects.

## Limits

- The current strongest generic lane is dataclass-centered. Projects without
  meaningful dataclass structure will get less value.
- Python is the only supported source language.
- Many relation families are still review-only because strong executable
  oracles are harder than relation discovery.
- Large targets may require dependency-specific disposable validation
  environments before generated tests can be judged fairly.

## Documentation

Static-analysis documentation lives under [docs/](docs/). Start with the
[documentation index](docs/index.md), which gives a reading order and a
topic-by-topic map. Key entries:

- [docs/architecture.md](docs/architecture.md): the single-page mental model —
  the `facts -> rules -> tests` pipeline, the trusted-vs-quarantined split, and
  the directory map. The best starting point.
- [docs/motivation.md](docs/motivation.md): the research vision behind the
  project (versioned here).
- [docs/workflow.md](docs/workflow.md): practical end-to-end workflow and
  examples of derived relations becoming tests.
- [docs/extraction-and-souffle.md](docs/extraction-and-souffle.md): lower-level
  extraction and Souffle workflow.
- [docs/test-generation.md](docs/test-generation.md): design notes for the
  generic dataclass-centered generator.
- [docs/llm-rule-layer.md](docs/llm-rule-layer.md): guidance for the experimental
  LLM-assisted rule lane.
- [docs/evaluation-and-roadmap.md](docs/evaluation-and-roadmap.md): detailed
  evaluation protocol, roadmap, and research backlog.
- [docs/layers/](docs/layers/): per-layer references for the Souffle backend
  (schema, effect, deduction, semantic).
- [docs/case-studies/](docs/case-studies/): the CutePetsBoston and type-checker
  case studies.
- [projects/type_checker/README.md](../type_checker/README.md):
  progressive validated composition case study (canonical docs in place).
