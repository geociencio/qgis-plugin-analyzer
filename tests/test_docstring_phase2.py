"""Tests for phase 2 docstring validation features."""

import ast
import tempfile
import textwrap
import unittest
from pathlib import Path

from analyzer.docstrings.validator import validate_file, validate_tree


def _validate(code: str, **kwargs):
    tree = ast.parse(textwrap.dedent(code))
    findings, public_items, noqa = validate_tree(tree, "plugin.py", **kwargs)
    return findings, public_items, noqa


class TestTypeHints(unittest.TestCase):
    def test_type_mismatch(self):
        findings, _, _ = _validate(
            '''
            """Module."""
            def run(value: int) -> int:
                """Run.

                Args:
                    value (str): Input.

                Returns:
                    str: Output.
                """
                return value
            ''',
            check_types=True,
        )

        codes = {finding.code for finding in findings}
        self.assertIn("DOCSTRING_ARG_TYPE_MISMATCH", codes)
        self.assertIn("DOCSTRING_RETURN_TYPE_MISMATCH", codes)

    def test_optional_and_union_normalization(self):
        findings, _, _ = _validate(
            '''
            """Module."""
            def run(value: int | None) -> int | None:
                """Run.

                Args:
                    value (Optional[int]): Input.

                Returns:
                    Optional[int]: Output.
                """
                return value
            ''',
            check_types=True,
        )

        self.assertEqual(findings, [])

    def test_missing_types_warn(self):
        findings, _, _ = _validate(
            '''
            """Module."""
            def run(value: int) -> int:
                """Run.

                Args:
                    value: Input.

                Returns:
                    Output.
                """
                return value
            ''',
            check_types=True,
        )

        codes = {finding.code for finding in findings}
        self.assertIn("DOCSTRING_MISSING_ARG_TYPE", codes)
        self.assertIn("DOCSTRING_MISSING_RETURN_TYPE", codes)


class TestPhase2Rules(unittest.TestCase):
    def test_yields_section(self):
        findings, _, _ = _validate(
            '''
            """Module."""
            def run():
                """Run.

                Yields:
                    int: Values.
                """
                yield 1
            '''
        )

        self.assertEqual(findings, [])

    def test_unknown_yield(self):
        findings, _, _ = _validate(
            '''
            """Module."""
            def run() -> None:
                """Run.

                Yields:
                    int: Values.
                """
                return None
            '''
        )

        self.assertIn("DOCSTRING_UNKNOWN_YIELD", {finding.code for finding in findings})

    def test_assert_requires_raises(self):
        findings, _, _ = _validate(
            '''
            """Module."""
            def run(value: int) -> None:
                """Run.

                Args:
                    value: Input.
                """
                assert value
            '''
        )

        self.assertIn("DOCSTRING_ASSERT_RAISES", {finding.code for finding in findings})

    def test_documented_assertion_error(self):
        findings, _, _ = _validate(
            '''
            """Module."""
            def run(value: int) -> None:
                """Run.

                Args:
                    value: Input.

                Raises:
                    AssertionError: If invalid.
                """
                assert value
            '''
        )

        self.assertEqual(findings, [])

    def test_property_does_not_require_returns(self):
        findings, _, _ = _validate(
            '''
            """Module."""
            class Value:
                """Value holder."""

                @property
                def current(self) -> int:
                    """Return the current value."""
                    return 1
            '''
        )

        self.assertNotIn("DOCSTRING_MISSING_RETURN", {finding.code for finding in findings})


class TestNoqa(unittest.TestCase):
    def test_noqa_on_definition_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plugin.py"
            path.write_text(
                textwrap.dedent(
                    '''
                    """Module."""
                    def run(value: int) -> None:  # noqa: DOCSTRING_UNDOCUMENTED_PARAM
                        """Run."""
                        return None
                    '''
                ),
                encoding="utf-8",
            )
            findings, _, noqa = validate_file(path, "plugin.py")

        self.assertEqual(findings, [])
        self.assertEqual(noqa, 1)

    def test_noqa_on_docstring_closing_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plugin.py"
            path.write_text(
                textwrap.dedent(
                    '''
                    """Module."""
                    def run(value: int) -> None:
                        """Run.
                        """  # noqa: DOCSTRING_UNDOCUMENTED_PARAM
                        return None
                    '''
                ),
                encoding="utf-8",
            )
            findings, _, _ = validate_file(path, "plugin.py")

        self.assertNotIn("DOCSTRING_UNDOCUMENTED_PARAM", {finding.code for finding in findings})


if __name__ == "__main__":
    unittest.main()
