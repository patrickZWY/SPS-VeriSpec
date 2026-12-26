# External sample projects

Put optional checkouts in this directory or set `SPS_TARGETS_DIR` to an absolute
path containing existing checkouts. For example, if the sample projects are
siblings of this repository, run the following from the repository root.

```bash
export SPS_TARGETS_DIR="$(realpath ..)"
python3 -m pytest projects/static_analysis/tests/test_python_to_souffle.py
```

| Directory name | Used by |
| --- | --- |
| `CutePetsBoston` | Live workbench, static analysis and the source-location integration test. The test expects the layout at revision `6ca25ad`. |
| `dacite` | Live workbench and conversion tests |
| `transformers` | Optional large-target analysis. Use the package source root and [validation requirements](../../projects/static_analysis/validation_requirements/transformers.txt). |

The sample checkouts are Git-ignored. Recorded workbench cases run without them.
The environment variable controls the integration test and workbench. For CLI
commands pass an explicit target such as `--target-project "$SPS_TARGETS_DIR/dacite"`.
