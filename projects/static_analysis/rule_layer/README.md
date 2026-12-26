# projects/static_analysis/rule_layer/ — experimental LLM rule lane

This directory holds the Souffle/Datalog source for the **experimental,
LLM-assisted rule lane** (the `llm` engine in `projects/static_analysis/tools/run_souffle_models.py` and
`projects/static_analysis/tools/run_static_analysis.py`). It is the counterpart to
[`projects/static_analysis/souffle_static_analysis/`](../souffle_static_analysis/), which holds the
**trusted static** backend.

Each entry point includes its trusted counterpart. Before the repository
split the two sets of rules were identical apart from paths. Keep experimental
additions in the files here so that the static lane cannot load them. For a
comparison with a pinned baseline, record the revision of the trusted rules.

Status: the latest evidence does **not** support this lane. In the 2026-05-24
CutePetsBoston and bounded Transformers comparison it produced no additional
semantic/test relation rows versus the static rules — the only difference was
provenance taint in combined reports. Treat it as experimental and keep it
quarantined.

For how to prompt the LLM during this phase, the base-fact schema, the prompt
template, and the review checklist, see
[`docs/llm-rule-layer.md`](../docs/llm-rule-layer.md).

The generic per-layer references (schema, effect, deduction, semantic) describe
the trusted backend and now live under [`docs/layers/`](../docs/layers/).
