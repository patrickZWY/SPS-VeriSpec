# Shared resources

| Resource | Producers and consumers |
| --- | --- |
| [generated_tests/](generated_tests/) | Static analysis and the type checker produce the suites. The workbench reads the same files and reports for replay. |
| [targets/](targets/README.md) | Optional local checkouts for integration tests, analysis and live workbench runs |
| [paths.py](paths.py) | Repository paths, generated suite location and external target configuration |
| [mutation.py](mutation.py) | Common mutation records, replacement and reporting for the two mutation drivers |
| [llm.py](llm.py) | Local JSON requests for static-analysis proposals and concept discovery |

Keep a single copy of each shared artifact. Project-specific results stay with
their owner. Use a scratch work directory for new runs. Direct generators can
write to `shared/generated_tests/` by default, so use `--output-dir` when
comparing a fresh run with a recorded suite.

Checked-in validation logs preserve the commands and machine paths from the
original runs. For current commands use the [project guides](../README.md).
