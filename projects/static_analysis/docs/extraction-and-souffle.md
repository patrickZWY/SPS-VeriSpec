# Python to Souffle Prototype

This repo now includes a Python AST extractor at `projects/static_analysis/tools/python_to_souffle.py`
that supports a Souffle-first workflow.

The important shift is scope:

- the extractor can still emit broad program facts
- but the recommended first modeling layer is every discoverable dataclass
- the goal is a candidate semantic model inventory, not immediate whole-program translation

## Current scope

The extractor emits Souffle-compatible base facts for:

- modules and file paths
- imports and import aliases
- class definitions, inheritance, and resolved inheritance candidates
- dataclasses and standard `@dataclass` options
- dataclass fields
- dataclass field default factories
- dataclass field type references and resolved dataclass field type references
- function and method definitions
- function names split from qualified names
- function parameter, return, and dataclass-return type references, including
  resolved candidates
- function calls
- resolved call targets and call arguments
- call protocol events such as validate/authenticate/publish/open/close
- class instantiations
- environment variable reads
- constructor keyword arguments
- direct and local-derived field-to-constructor-argument flows
- local variable dependencies on dataclass fields
- call-result assignments
- resolved call-result assignments and return-call sites
- local dataclass value assignments
- condition attribute reads
- branch conditions and normalized condition atoms
- local aliases, loop/comprehension iteration and filters, assertions, context
  managers, await/yield expressions, pattern matches, and subscript access
- literal and `None` returns
- assigned literals and constructor argument literals
- constructor/return string-composition markers for f-strings, joins, format calls, and simple concatenation
- numeric literals and numeric local assignments
- `len(...)` calls, numeric comparisons, and string slice upper bounds
- syntactic method override candidates

By default it skips `tests/` and `manual_testing/` so the initial model stays
focused on application code.

## Recommended first workflow

1. Extract facts for the target Python project.
2. Model all discovered dataclasses.
3. Let the LLM and the user review that candidate model inventory.
4. Run effect, deduction, and test-target rules over the dataclass inventory.
5. Run the semantic/static-analysis layer for value flow, boundary behavior,
   interprocedural summaries, slicing, abstract states, protocol candidates, and
   common-AST relations.
6. Generate tests only from conservative relations with executable oracles, and
   keep lower-confidence relations as review candidates.
7. Validate generated tests, then measure relation-to-test yield, coverage
   deltas, and mutation score against the target checkout.

Current lesson from the dacite and Transformers experiments: relation discovery
and executable oracle generation should be evaluated separately. The Datalog
layer can find useful dataclass facts even when the old CutePetsBoston-style
transform generator emits no tests. Generic runtime dataclass schema,
constructor/default, and conversion-profile oracles are the portable layer. A
large target such as Transformers also requires dependency-aware validation:
missing packages such as `torch` can turn otherwise valid generated tests into
import skips. Keep those target dependencies in a disposable validation venv and
delete it after validation/evaluation so the main development environment stays
small and reproducible.

The dataclass inventory is still the right first step. The current workflow no
longer stops there: later layers deliberately add lightweight semantic and
static-analysis facts without attempting a full Souffle translation of an entire
Python program.

For agent-run project evaluations, follow the full reporting protocol in
[evaluation-and-roadmap.md](evaluation-and-roadmap.md): prefer `projects/static_analysis/tools/evaluate_pipeline.py` for a consolidated run, or run
the Python fact baseline, the Souffle backend, test generation, validation,
coverage/evaluation, generator semantic-coverage measurement, mutation
evaluation, and optional invariant/metamorphic lanes manually when you need
stage-by-stage inspection.

## Preferred evaluation entry point

For most full-target runs, start with the orchestrated pipeline:

```bash
python3 projects/static_analysis/tools/evaluate_pipeline.py \
  --target-project <python-project> \
  --project-name <project-name> \
  --work-dir /tmp/sps-<project-name>-eval
```

Optional lanes:

- `--with-static-metamorphic` to validate stable derived relations under
  source/fact-preserving transforms.
- `--with-invariants --invariant-spec <call-specs.json>` to mine quarantined
  structured-output invariants from replayable call specs.
- `--with-plateau` to generate quarantined plateau/LLM candidate prompts and,
  when provided, proposal-backed candidate tests.
- mutation evaluation is included by default; use `--skip-mutation` to disable
  it for lightweight runs.

This produces:

- `/tmp/sps-<project-name>-eval/pipeline_report.md`
- `/tmp/sps-<project-name>-eval/pipeline_report.json`

## Generate facts

```bash
python3 projects/static_analysis/tools/python_to_souffle.py <python-project> \
  --souffle-facts-dir /tmp/project-facts
```

This writes one `.facts` file per relation.

You can still inspect a human-readable debug view:

```bash
python3 projects/static_analysis/tools/python_to_souffle.py <python-project> --format debug | sed -n '1,20p'
```

## Generic dataclass modeling

The generic dataclass-first Souffle program is:

```bash
mkdir -p /tmp/project-out
souffle -F /tmp/project-facts -D /tmp/project-out \
  projects/static_analysis/souffle_static_analysis/dataclass_schema_model.dl
```

This program uses Souffle record types to keep field metadata structured rather
than flattening everything into stringly relations.

Useful outputs:

- `modeled_dataclass.csv`
- `dataclass_field_shape.csv`
- `required_field.csv`
- `optional_field.csv`
- `defaulted_field.csv`
- `factory_backed_field.csv`
- `dataclass_dependency.csv`
- `reachable_dataclass_dependency.csv`
- `dataclass_shape.csv`

## Generic dataclass-to-effects modeling

After the schema layer, the next generic program is:

```bash
mkdir -p /tmp/project-effect-out
souffle -F /tmp/project-facts -D /tmp/project-effect-out \
  projects/static_analysis/souffle_static_analysis/dataclass_effect_model.dl
```

This program associates dataclasses with surrounding effects through:

- typed parameters
- typed returns
- dataclass constructor sites
- field reads and writes
- calls
- environment reads
- exception handling and raises
- dataclass-to-dataclass transformations

Useful outputs:

- `dataclass_function.csv`
- `dataclass_field_effect.csv`
- `dataclass_effect.csv`
- `dataclass_transformation.csv`
- `function_call_edge.csv`
- `reachable_function_call.csv`
- `interprocedural_dataclass_function.csv`
- `interprocedural_dataclass_field_effect.csv`
- `interprocedural_dataclass_effect.csv`

## Generic deduction over surfaced relations

Once schema and effect relations exist, the next generic layer is deduction:

```bash
mkdir -p /tmp/project-deduction-out
souffle -F /tmp/project-facts -D /tmp/project-deduction-out \
  projects/static_analysis/souffle_static_analysis/dataclass_deduction_model.dl
```

This layer surfaces higher-level relationships such as:

- direct and reachable dataclass transformations
- entry, bridge, and terminal dataclasses
- field-to-transformation relationships
- unread required fields
- effectful dataclasses

Useful outputs:

- `dataclass_transform.csv`
- `reachable_dataclass_transform.csv`
- `bridge_dataclass.csv`
- `entry_dataclass.csv`
- `terminal_dataclass.csv`
- `field_to_dataclass_transform.csv`
- `unread_required_field.csv`
- `effectful_dataclass.csv`
- `function_call_edge.csv`
- `reachable_function_call.csv`
- `interprocedural_function_dataclass.csv`
- `interprocedural_field_use_in_function.csv`
- `interprocedural_dataclass_transform.csv`

## Generic dataclass test-target modeling

After schema, effect, and deduction, the next generic layer is test-target
modeling:

```bash
mkdir -p /tmp/project-test-out
souffle -F /tmp/project-facts -D /tmp/project-test-out \
  projects/static_analysis/souffle_static_analysis/dataclass_test_model.dl
```

This layer derives relations intended to drive tests and design review:

- mutable versus frozen dataclasses
- optional and required field test targets
- frozen dataclasses that still contain mutable factory-backed fields
- class methods that accept, return, or construct dataclasses
- method-level dataclass transformations
- interprocedural method-level dataclass transformations
- field-to-constructor-argument mappings
- interprocedural field-to-constructor-argument mappings reached through calls
- local dependency mappings through aliases and composed expressions
- optional fields read in branch conditions
- dataclass contracts inherited or overridden by subclasses

Useful outputs:

- `class_method_uses_dataclass.csv`
- `method_dataclass_transform.csv`
- `method_field_to_constructor_arg.csv`
- `interprocedural_method_dataclass_transform.csv`
- `interprocedural_method_field_to_constructor_arg.csv`
- `transform_optional_field_test_target.csv`
- `transform_required_field_test_target.csv`
- `optional_field_read_in_condition.csv`
- `frozen_contains_mutable_field.csv`
- `override_dataclass_contract.csv`

## Generic semantic modeling

After schema, effect, deduction, and test-target modeling, the semantic layer
derives conservative behavioral obligations from value flow, literals, strings,
numeric bounds, interprocedural call summaries, slicing, abstract states, and
protocol-order candidates:

```bash
mkdir -p /tmp/project-semantic-out
souffle -F /tmp/project-facts -D /tmp/project-semantic-out \
  projects/static_analysis/souffle_static_analysis/semantic_model.dl
```

This layer does not try to prove full runtime behavior. It surfaces semantic
candidates that can be validated with concrete tests:

- semantic field flows from source dataclass fields into target dataclass fields
- composed semantic field flows across multiple dataclass transformations
- required fields that are observable through string-valued outputs
- required fields that appear lossy in a transform
- boolean and string literal constructor values for dataclass fields
- string composition targets
- numeric bounds and boundary-test candidates around comparisons and slicing
- conflicting numeric-bound candidates
- call-parameter bindings and interprocedural local field flow
- observable and backward output slices
- external-call field slices and control-dependence slices
- abstract value/numeric states for nullness, emptiness, string length, and
  status/result literals
- nullable use-before-guard candidates
- typestate transitions and protocol obligation candidates

Useful outputs:

- `semantic_field_flow.csv`
- `composed_semantic_field_flow.csv`
- `function_summary_input_to_output.csv`
- `call_parameter_binding.csv`
- `interprocedural_local_field_flow.csv`
- `interprocedural_method_transform.csv`
- `interprocedural_field_flow.csv`
- `multi_hop_interprocedural_field_flow.csv`
- `observable_output_slice.csv`
- `backward_output_slice.csv`
- `function_backward_slice.csv`
- `external_call_field_slice.csv`
- `control_dependence_slice.csv`
- `abstract_value_state.csv`
- `abstract_numeric_state.csv`
- `nullable_use_before_guard_candidate.csv`
- `typestate_transition.csv`
- `protocol_obligation_candidate.csv`
- `typestate_protocol_violation.csv`
- `observable_required_field.csv`
- `lossy_required_field_candidate.csv`
- `dataclass_bool_literal.csv`
- `dataclass_string_literal.csv`
- `string_composition_target.csv`
- `numeric_bound.csv`
- `boundary_test_candidate.csv`
- `boundary_behavior.csv`
- `helper_boundary_behavior.csv`
- `numeric_bound_conflict_candidate.csv`
- `alias_attribute_read.csv`
- `dataclass_collection_iteration.csv`
- `asserted_dataclass_field.csv`
- `matched_dataclass_subject.csv`
- `async_obligation_candidate.csv`
- `generator_output_candidate.csv`

## One-command runner

There is also a generic runner:

```bash
python3 projects/static_analysis/tools/run_static_analysis.py <python-project> \
  --engine souffle \
  --work-dir /tmp/project-run
```

This executes extraction plus the schema, effect, deduction, test-target, and
semantic models, then writes a Markdown summary to:

```text
/tmp/project-run/summary.md
```

For comparison, the Python-only baseline runs just the extractor and fact
inventory without any Souffle-derived relations:

```bash
python3 projects/static_analysis/tools/run_static_analysis.py <python-project> \
  --engine python \
  --work-dir /tmp/project-python-run
```

## Example on CutePetsBoston

```bash
python3 projects/static_analysis/tools/python_to_souffle.py shared/targets/CutePetsBoston \
  --souffle-facts-dir /tmp/cutepets-facts
mkdir -p /tmp/cutepets-dataclass-out
souffle -F /tmp/cutepets-facts -D /tmp/cutepets-dataclass-out \
  projects/static_analysis/souffle_static_analysis/dataclass_schema_model.dl

mkdir -p /tmp/cutepets-effect-out
souffle -F /tmp/cutepets-facts -D /tmp/cutepets-effect-out \
  projects/static_analysis/souffle_static_analysis/dataclass_effect_model.dl

mkdir -p /tmp/cutepets-deduction-out
souffle -F /tmp/cutepets-facts -D /tmp/cutepets-deduction-out \
  projects/static_analysis/souffle_static_analysis/dataclass_deduction_model.dl

mkdir -p /tmp/cutepets-test-out
souffle -F /tmp/cutepets-facts -D /tmp/cutepets-test-out \
  projects/static_analysis/souffle_static_analysis/dataclass_test_model.dl

mkdir -p /tmp/cutepets-semantic-out
souffle -F /tmp/cutepets-facts -D /tmp/cutepets-semantic-out \
  projects/static_analysis/souffle_static_analysis/semantic_model.dl

python3 projects/static_analysis/tools/run_static_analysis.py shared/targets/CutePetsBoston --engine souffle --work-dir /tmp/cutepets-run
```

## Verification

The extractor has a stdlib-only test module:

```bash
python3 -m unittest projects.static_analysis.tests.test_python_to_souffle -v
```

You can also validate the current generic models directly with Souffle:

```bash
python3 projects/static_analysis/tools/python_to_souffle.py shared/targets/CutePetsBoston --souffle-facts-dir /tmp/cutepets-facts

mkdir -p /tmp/cutepets-dataclass-out
souffle -F /tmp/cutepets-facts -D /tmp/cutepets-dataclass-out \
  projects/static_analysis/souffle_static_analysis/dataclass_schema_model.dl

mkdir -p /tmp/cutepets-effect-out
souffle -F /tmp/cutepets-facts -D /tmp/cutepets-effect-out \
  projects/static_analysis/souffle_static_analysis/dataclass_effect_model.dl

mkdir -p /tmp/cutepets-deduction-out
souffle -F /tmp/cutepets-facts -D /tmp/cutepets-deduction-out \
  projects/static_analysis/souffle_static_analysis/dataclass_deduction_model.dl

mkdir -p /tmp/cutepets-test-out
souffle -F /tmp/cutepets-facts -D /tmp/cutepets-test-out \
  projects/static_analysis/souffle_static_analysis/dataclass_test_model.dl

mkdir -p /tmp/cutepets-semantic-out
souffle -F /tmp/cutepets-facts -D /tmp/cutepets-semantic-out \
  projects/static_analysis/souffle_static_analysis/semantic_model.dl

python3 projects/static_analysis/tools/run_static_analysis.py shared/targets/CutePetsBoston --engine souffle --work-dir /tmp/cutepets-run
```
