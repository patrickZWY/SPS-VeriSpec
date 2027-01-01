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

## Publishing reports

The recorded validation reports preserve test results. Their commands use the
current repository layout and `python` for the interpreter. New reports use
relative paths inside the repository. External inputs appear as
`$GENERATED_TESTS`, `$TARGET_PROJECT` and `$ORACLE_MANIFEST`.

Keep secrets out of pytest arguments and output. Review the report before
publishing it. From the repository root, run `python3 -m shared.report_privacy`
to check tracked files for user profile paths. The [privacy workflow](../.github/workflows/privacy.yml)
also runs detect-secrets on pushes and pull requests.
