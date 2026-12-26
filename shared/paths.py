"""Locations shared by the CLI tools, integration tests and replay workbench."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC_ANALYSIS = ROOT / "projects" / "static_analysis"
GENERATED = ROOT / "shared" / "generated_tests"
TARGETS = Path(os.environ.get("SPS_TARGETS_DIR", ROOT / "shared" / "targets")).expanduser().resolve()
