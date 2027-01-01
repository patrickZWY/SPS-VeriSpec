from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from projects.static_analysis.tools.validate_generated_tests import ROOT, write_report
from shared.report_privacy import redact_home_paths


class ReportPrivacyTests(unittest.TestCase):
    def test_profile_redaction_keeps_useful_suffixes(self) -> None:
        for home in ("/" + "Users", "/" + "home", "C:" + r"\Users", "D:" + r"\\Users"):
            separator = "/" if home.startswith("/") else "\\"
            path = separator.join((home, "Sample O'Neil", "tests", "test_case.py"))
            with self.subTest(home=home):
                self.assertEqual(
                    redact_home_paths(f'File "{path}", line 7'),
                    f'File "~{separator}tests{separator}test_case.py", line 7',
                )

    def test_urls_and_relative_paths_are_unchanged(self) -> None:
        for value in (
            "docs/home/intro.md",
            "https://example.org/users/demo",
            "/api/users/demo",
            "shared/targets/demo",
        ):
            self.assertEqual(redact_home_paths(value), value)

    def test_validation_report_hides_checkout_command_and_pytest_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "validation_report.md"
            external = Path(tmp) / "private checkout"
            generated = ROOT / "shared" / "generated_tests" / "sample"
            manifest = external / "oracle.json"
            command = [str(external / "bin/python"), "-m", "pytest", "-q", str(generated), "-rs"]
            output = f"File {external}/module.py\n{generated}/test_case.py\n1 passed"
            write_report(report, generated, external, command, 0, {"passed": 1}, output, manifest, "ok")
            text = report.read_text(encoding="utf-8")
            self.assertNotIn(str(ROOT), text)
            self.assertNotIn(tmp, text)
            self.assertIn("$TARGET_PROJECT/module.py", text)
            self.assertIn("$ORACLE_MANIFEST", text)
            self.assertIn(f"python -m pytest -q ./{generated.relative_to(ROOT)} -rs", text)
            self.assertIn("1 passed", text)
            self.assertEqual(command[0], str(external / "bin/python"))
