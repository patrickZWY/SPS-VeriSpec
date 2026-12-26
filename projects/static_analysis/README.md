# Static analysis and test generation

Run the commands below from the [repository root](../../README.md).

SPS-VeriSpec is an experimental static-analysis and test-generation prototype
for Python projects. It extracts Python AST facts, runs Souffle Datalog rules
over them, and turns the high-confidence derived relations (dataclass schemas,
field flows, conversion obligations, boundaries) into executable pytest tests,
while everything weaker is reported as review candidates. The trusted path is
fully static; optional LLM-assisted lanes exist but stay quarantined and never
become trusted evidence without a human promoting them.

## Quick start

Prerequisites: Python 3.12, [Souffle](https://souffle-lang.github.io/install)
on `PATH`, and `pytest` in your environment.

Run the whole pipeline on a target project:

```bash
python3 projects/static_analysis/tools/evaluate_pipeline.py \
  --target-project /path/to/python-project \
  --project-name myproject \
  --work-dir /tmp/sps-myproject-eval
```

This writes `pipeline_report.md` and `pipeline_report.json` under the work
dir. Optional lanes: `--with-static-metamorphic`, `--with-invariants
--invariant-spec <call-specs.json>`, `--with-plateau`, `--skip-mutation`, and
`--with-plateau --with-local-llm-semantic-assist` for the quarantined
local-model lane (see [../workbench/README.md](../workbench/README.md)).

For raw static-analysis output without test generation:

```bash
python3 projects/static_analysis/tools/run_static_analysis.py /path/to/python-project \
  --engine souffle \
  --work-dir /tmp/sps-analysis-run
```

## Browser workbench

```bash
python3 -m pip install -r projects/workbench/requirements-demo.txt
python3 -m projects.workbench.sps_agent.server --host 127.0.0.1 --port 8765
```

Open `http://127.0.0.1:8765`. It replays checked-in cases by default and only
runs allowlisted local targets through `POST /api/run`. Public walkthroughs use
`projects/workbench/scripts/run_demo_tunnel.sh`; see
[../workbench/README.md](../workbench/README.md).

## Test

```bash
python3 -m pytest projects/static_analysis/tests
```

## Where to go next

- [docs/index.md](docs/index.md): the documentation map and reading order.
- [docs/architecture.md](docs/architecture.md): the `facts -> rules -> tests`
  pipeline, the trusted-vs-quarantined split, the tool inventory, and the
  directory map. Best single starting point.
- [docs/workflow.md](docs/workflow.md): stage-by-stage commands with recorded
  evidence.
- [docs/evaluation-and-roadmap.md](docs/evaluation-and-roadmap.md): current
  status and limits, the evaluation protocol, and the research backlog.
- [docs/case-studies/](docs/case-studies/): CutePetsBoston and the
  type-checker study. The latter's canonical docs live in
  [../type_checker/README.md](../type_checker/README.md).
- [Sample targets](../../shared/targets/README.md) (`CutePetsBoston/`, `dacite/`, `transformers/`) are local
  checkouts that are gitignored; clone them yourself before running the case
  studies. Generated artifacts from prior runs are under
  [shared/generated_tests/](../../shared/generated_tests/).
