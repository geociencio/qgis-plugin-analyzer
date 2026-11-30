"""Tests for the docs validation baseline."""

import json
import tempfile
import textwrap
import unittest
from pathlib import Path

from analyzer.docstrings.baseline import (
    filter_baseline,
    intersection,
    load_baseline,
    write_baseline,
)
from analyzer.docstrings.validator import validate_file


class TestDocsBaseline(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.path = self.root / "plugin.py"
        self.path.write_text(
            textwrap.dedent(
                '''
                """Module."""
                def run(value: int, other: int) -> None:
                    """Run.

                    Args:
                        value: Input.
                    """
                    return None
                '''
            ),
            encoding="utf-8",
        )
        self.baseline = self.root / "baseline.json"

    def tearDown(self):
        self._tmp.cleanup()

    def _findings(self):
        return validate_file(self.path, "plugin.py")[0]

    def test_generate_and_filter(self):
        findings = self._findings()
        write_baseline(self.baseline, findings)

        loaded = load_baseline(self.baseline)
        kept, ignored = filter_baseline(self._findings(), loaded)

        self.assertEqual(kept, [])
        self.assertEqual(ignored, len(findings))

    def test_line_shift_keeps_key(self):
        findings = self._findings()
        write_baseline(self.baseline, findings)
        self.path.write_text("\n\n" + self.path.read_text(), encoding="utf-8")

        kept, _ = filter_baseline(self._findings(), load_baseline(self.baseline))

        self.assertEqual(kept, [])

    def test_intersection_removes_fixed_entries(self):
        findings = self._findings()
        write_baseline(self.baseline, findings)
        old = load_baseline(self.baseline)
        current = findings[:1]

        self.assertEqual(intersection(old, current), {findings[0].baseline_key()})

    def test_null_section_and_expected_round_trip(self):
        self.path.write_text(
            '"""Module."""\n\ndef undocumented() -> None:\n    return None\n',
            encoding="utf-8",
        )
        findings = self._findings()
        self.assertTrue(any(finding.section is None for finding in findings))
        write_baseline(self.baseline, findings)

        payload = json.loads(self.baseline.read_text(encoding="utf-8"))
        self.assertTrue(all(entry["section"] == "" for entry in payload["entries"]))

        kept, _ = filter_baseline(findings, load_baseline(self.baseline))
        self.assertEqual(kept, [])

    def test_invalid_baseline(self):
        self.baseline.write_text(json.dumps({"schema": "wrong"}), encoding="utf-8")

        with self.assertRaises(ValueError):
            load_baseline(self.baseline)


if __name__ == "__main__":
    unittest.main()
