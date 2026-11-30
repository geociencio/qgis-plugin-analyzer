"""CLI tests for phase 2 docs options."""

import contextlib
import io
import json
import tempfile
import textwrap
import unittest
from pathlib import Path

from analyzer.cli import CLIApp


class TestDocsCommandPhase2(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _write(self, name: str, content: str) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(content), encoding="utf-8")
        return path

    def _run(self, *args: str) -> tuple[int, str]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = CLIApp().run(["docs", "validate", *args])
        return code, output.getvalue()

    def test_baseline_generate_and_suppress(self):
        self._write(
            "plugin.py",
            '''
            """Module."""
            def run(value: int, other: int) -> None:
                """Run.

                Args:
                    value: Input.
                """
                return None
            ''',
        )
        baseline = self.root / "baseline.json"

        code, _ = self._run(
            str(self.root), "--baseline", str(baseline), "--generate-baseline", "--json"
        )
        self.assertEqual(code, 0)

        code, output = self._run(str(self.root), "--baseline", str(baseline), "--strict", "--json")
        payload = json.loads(output)

        self.assertEqual(code, 0)
        self.assertEqual(payload["summary"]["baseline_ignored"], 1)

    def test_new_finding_fails_strict_with_baseline(self):
        self._write(
            "plugin.py",
            '''
            """Module."""
            def run(value: int) -> None:
                """Run.

                Args:
                    value: Input.
                """
                return None
            ''',
        )
        baseline = self.root / "baseline.json"
        self._run(str(self.root), "--baseline", str(baseline), "--generate-baseline")
        self._write(
            "plugin.py",
            '''
            """Module."""
            def run(value: int, other: int) -> None:
                """Run.

                Args:
                    value: Input.
                """
                return None
            ''',
        )

        code, output = self._run(str(self.root), "--baseline", str(baseline), "--strict", "--json")
        payload = json.loads(output)

        self.assertEqual(code, 1)
        self.assertEqual(payload["findings"][0]["code"], "DOCSTRING_UNDOCUMENTED_PARAM")

    def test_profile_config_and_cli_override(self):
        self._write(
            "pyproject.toml",
            """
            [tool.qgis-analyzer.profiles.default.rules.DOCSTRING]
            check_types = true
            """,
        )
        self._write(
            "plugin.py",
            '''
            """Module."""
            def run(value: int) -> int:
                """Run.

                Args:
                    value (str): Input.

                Returns:
                    int: Output.
                """
                return value
            ''',
        )

        code, output = self._run(str(self.root), "--profile", "default", "--json")
        payload = json.loads(output)
        self.assertIn("DOCSTRING_ARG_TYPE_MISMATCH", payload["summary"]["by_code"])

        code, output = self._run(
            str(self.root), "--profile", "default", "--no-check-types", "--json"
        )
        payload = json.loads(output)

        self.assertEqual(code, 0)
        self.assertNotIn("DOCSTRING_ARG_TYPE_MISMATCH", payload["summary"]["by_code"])

    def test_noqa_and_no_noqa(self):
        self._write(
            "plugin.py",
            '''
            """Module."""
            def run(value: int) -> None:  # noqa: DOCSTRING_UNDOCUMENTED_PARAM
                """Run."""
                return None
            ''',
        )

        code, output = self._run(str(self.root), "--json")
        payload = json.loads(output)
        self.assertEqual(code, 0)
        self.assertEqual(payload["summary"]["noqa_ignored"], 1)

        code, _ = self._run(str(self.root), "--no-noqa", "--strict")
        self.assertEqual(code, 1)

    def test_invalid_baseline_exit_two(self):
        self._write("plugin.py", '"""Module."""\ndef run() -> None:\n    """Run."""\n')
        baseline = self.root / "bad.json"
        baseline.write_text("{}", encoding="utf-8")

        code, _ = self._run(str(self.root), "--baseline", str(baseline))

        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
