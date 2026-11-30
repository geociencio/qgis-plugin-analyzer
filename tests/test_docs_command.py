"""CLI integration tests for ``docs validate``."""

import contextlib
import io
import json
import tempfile
import textwrap
import unittest
from pathlib import Path

from analyzer.cli import CLIApp


class TestDocsCommand(unittest.TestCase):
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

    def test_clean_docstrings_exit_zero(self):
        self._write(
            "plugin.py",
            '''
            """Module."""
            def run(value: int) -> int:
                """Run.

                Args:
                    value: Input.

                Returns:
                    The value.
                """
                return value
            ''',
        )

        code, output = self._run(str(self.root), "--strict")

        self.assertEqual(code, 0)
        self.assertIn("No docstring findings", output)

    def test_missing_parameter_strict_exit_one(self):
        self._write(
            "plugin.py",
            '''
            """Module."""
            def run(value: int, other: int) -> int:
                """Run.

                Args:
                    value: Input.

                Returns:
                    The value.
                """
                return value
            ''',
        )

        code, output = self._run(str(self.root), "--strict")

        self.assertEqual(code, 1)
        self.assertIn("DOCSTRING_UNDOCUMENTED_PARAM", output)

    def test_json_envelope(self):
        self._write(
            "plugin.py",
            '''
            """Module."""
            def run(value: int) -> int:
                """Run.

                Args:
                    value: Input.

                Returns:
                    The value.
                """
                return value
            ''',
        )

        code, output = self._run(str(self.root), "--json")
        payload = json.loads(output)

        self.assertEqual(code, 0)
        self.assertEqual(payload["schema"], "qgis-analyzer-docs")
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["summary"]["files"], 1)
        self.assertEqual(payload["findings"], [])
        self.assertEqual(payload["exit_code"], 0)

    def test_style_mismatch_is_strict_failure(self):
        self._write(
            "plugin.py",
            '''
            """Module."""
            def run() -> None:
                """Run.

                Parameters
                ----------
                """
            ''',
        )

        code, output = self._run(str(self.root), "--style", "google", "--strict")

        self.assertEqual(code, 1)
        self.assertIn("DOCSTRING_STYLE_MISMATCH", output)

    def test_exclude_respects_ignore_matcher(self):
        self._write(
            "good.py",
            '''
            """Module."""
            def run() -> None:
                """Run."""
                return None
            ''',
        )
        self._write("ignored.py", '"""Module."""\ndef broken(:\n')

        code, output = self._run(str(self.root), "--exclude", "ignored.py", "--json")
        payload = json.loads(output)

        self.assertEqual(code, 0)
        self.assertEqual(payload["summary"]["files"], 1)

    def test_invalid_path_exit_two(self):
        code, _ = self._run(str(self.root / "missing"))

        self.assertEqual(code, 2)

    def test_skip_short_docstrings(self):
        self._write(
            "plugin.py",
            '''
            """Module."""
            def run(value: int) -> None:
                """Only a summary."""
                return None
            ''',
        )

        code, output = self._run(str(self.root), "--skip-short-docstrings", "--strict", "--json")
        payload = json.loads(output)

        self.assertEqual(code, 0)
        self.assertEqual(payload["findings"], [])


if __name__ == "__main__":
    unittest.main()
