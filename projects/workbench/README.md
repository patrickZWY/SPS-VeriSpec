# SPS-VeriSpec Agent Workbench

Run commands from the [repository root](../../README.md). See [target setup](../../shared/targets/README.md) for live runs.

The local demo agent serves a browser workbench over checked-in replay artifacts
and can run allowlisted local targets for scheduled walkthroughs.

```bash
python3 -m pip install -r projects/workbench/requirements-demo.txt
python3 -m projects.workbench.sps_agent.server --host 127.0.0.1 --port 8765
```

Equivalent wrapper:

```bash
bash projects/workbench/scripts/run_demo_agent.sh --port 8765
```

For scheduled public walkthroughs, use a dedicated Cloudflare tunnel. Set
`SPS_AGENT_TUNNEL` to the name of your configured tunnel. The wrapper exits
before invoking `cloudflared` if the name is missing or blank. By default it
connects to the loopback service on port 8765. Set `SPS_AGENT_ORIGIN` to use
a different local service URL.

Replace the example tunnel name before running the wrapper.

```bash
SPS_AGENT_TUNNEL=example-workbench bash projects/workbench/scripts/run_demo_tunnel.sh
```

Public visitors can browse recorded results. `POST /api/run` accepts only
local requests for allowlisted case IDs. It accepts no uploads or project
paths.

## Local LLM Semantic Assist

The agent can use a local model, such as a Qwen model served by Ollama or an
OpenAI-compatible local server, to propose semantic information for hard
test-generation cases. This stays in the quarantined candidate lane: the model
does not edit the trusted static rules and does not promote tests by itself.

Typical flow:

```bash
python3 projects/static_analysis/tools/evaluate_pipeline.py \
  --target-project /path/to/project \
  --project-name sample \
  --work-dir /tmp/sps-sample \
  --with-plateau \
  --with-local-llm-semantic-assist \
  --local-llm-model qwen2.5-coder:7b
```

Manual flow:

```bash
python3 projects/static_analysis/tools/llm_candidate_generation.py \
  --analysis-dir /tmp/sps-sample/analysis \
  --generated-tests /tmp/sps-sample/generated_tests/sample

python3 projects/static_analysis/tools/local_llm_semantic_assist.py \
  --input /tmp/sps-sample/generated_tests/sample/llm_plateau_input.json \
  --output /tmp/sps-sample/generated_tests/sample/local_llm_semantic_proposals.json \
  --model qwen2.5-coder:7b

python3 projects/static_analysis/tools/llm_candidate_generation.py \
  --analysis-dir /tmp/sps-sample/analysis \
  --generated-tests /tmp/sps-sample/generated_tests/sample \
  --llm-proposals /tmp/sps-sample/generated_tests/sample/local_llm_semantic_proposals.json
```

The proposal file uses the existing `--llm-proposals` shape and is rendered into
quarantined candidate tests plus a manifest. Run validation before any manual
promotion.

## API

- `GET /api/health`: service status, mode, and live-enabled cases.
- `GET /api/cases`: replay case manifests and compact metrics.
- `GET /api/cases/{case_id}`: normalized graph, metrics, artifacts, and safe excerpts.
- `GET /api/cases/{case_id}/artifacts/{artifact_id}`: checked-in replay artifact text.
- `POST /api/run`: allowlisted local live run through `projects/static_analysis/tools/evaluate_pipeline.py`.
- `projects/static_analysis/tools/local_llm_semantic_assist.py`: optional local-model proposal generator
  for quarantined semantic test candidates.

## Example deployment

Keep the FastAPI service bound to loopback. During a walkthrough, the tunnel
can connect the local service to a public reverse proxy. For example, a proxy
at `workbench.example.org` could forward traffic to `replay.example.org`.
Both names are reserved examples. Keep the actual deployment configuration
outside the repository.

When the tunnel is down, the proxy should serve an offline page explaining
that live analysis requires a scheduled local run.
