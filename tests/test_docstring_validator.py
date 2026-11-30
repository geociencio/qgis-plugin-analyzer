"""Tests for structural docstring validation."""

import ast
import textwrap
import unittest

from analyzer.docstrings.validator import validate_tree


def _validate(code: str, **kwargs):
    tree = ast.parse(textwrap.dedent(code))
    findings, public_items, _ = validate_tree(tree, "plugin.py", **kwargs)
    return findings, public_items


def _codes(findings) -> set[str]:
    return {finding.code for finding in findings}


class TestDocstringValidator(unittest.TestCase):
    def test_clean_function(self):
        findings, public_items = _validate(
            '''
            """Module."""
            def run(value: int) -> int:
                """Return the value.

                Args:
                    value: Input value.

                Returns:
                    The same value.

                Raises:
                    ValueError: If the value is zero.
                """
                if value == 0:
                    raise ValueError("zero")
                return value
            '''
        )

        self.assertEqual(findings, [])
        self.assertEqual(public_items, 2)

    def test_missing_and_unknown_parameter(self):
        findings, _ = _validate(
            '''
            """Module."""
            def run(first: int, second: int) -> None:
                """Run.

                Args:
                    first: First value.
                    extra: Not in the signature.
                """
                return None
            '''
        )

        self.assertIn("DOCSTRING_UNDOCUMENTED_PARAM", _codes(findings))
        self.assertIn("DOCSTRING_UNKNOWN_PARAM", _codes(findings))

    def test_explicit_return_none_does_not_require_returns(self):
        findings, _ = _validate(
            '''
            """Module."""
            def run() -> None:
                """Run."""
                return None
            '''
        )

        self.assertNotIn("DOCSTRING_MISSING_RETURN", _codes(findings))

    def test_missing_return_section(self):
        findings, _ = _validate(
            '''
            """Module."""
            def run(value: int) -> int:
                """Run.

                Args:
                    value: Input value.
                """
                return value
            '''
        )

        self.assertEqual(_codes(findings), {"DOCSTRING_MISSING_RETURN"})

    def test_missing_yield_section(self):
        findings, _ = _validate(
            '''
            """Module."""
            def run() -> None:
                """Run."""
                yield 1
            '''
        )

        self.assertIn("DOCSTRING_MISSING_YIELD", _codes(findings))

    def test_missing_and_unknown_raises(self):
        findings, _ = _validate(
            '''
            """Module."""
            def run() -> None:
                """Run.

                Raises:
                    TypeError: Documented but not raised.
                """
                raise ValueError("bad")
            '''
        )

        self.assertIn("DOCSTRING_MISSING_RAISES", _codes(findings))
        self.assertIn("DOCSTRING_UNKNOWN_RAISE", _codes(findings))

    def test_style_mismatch(self):
        findings, _ = _validate(
            '''
            """Module."""
            def run() -> None:
                """Run.

                Parameters
                ----------
                """
            ''',
            style="google",
        )

        self.assertIn("DOCSTRING_STYLE_MISMATCH", _codes(findings))

    def test_private_function_is_skipped_by_default(self):
        findings, _ = _validate(
            '''
            """Module."""
            def _helper():
                return 1
            '''
        )

        self.assertEqual(findings, [])

    def test_private_function_is_included_on_request(self):
        findings, _ = _validate(
            '''
            """Module."""
            def _helper():
                return 1
            ''',
            include_private=True,
        )

        self.assertIn("DOCSTRING_MISSING", _codes(findings))

    def test_short_docstring_can_be_skipped(self):
        code = '''
        """Module."""
        def run(value: int) -> None:
            """Only a summary."""
            return None
        '''
        normal, _ = _validate(code)
        skipped, _ = _validate(code, skip_short_docstrings=True)

        self.assertIn("DOCSTRING_UNDOCUMENTED_PARAM", _codes(normal))
        self.assertEqual(skipped, [])

    def test_init_docstring_is_validated(self):
        findings, _ = _validate(
            '''
            """Module."""
            class Plugin:
                """Plugin."""

                def __init__(self, value: int) -> None:
                    """Initialize.

                    Args:
                        value: Input value.
                    """
                    self.value = value
            '''
        )

        self.assertEqual(findings, [])

    def test_missing_class_docstring(self):
        findings, _ = _validate(
            '''
            """Module."""
            class Plugin:
                pass
            '''
        )

        self.assertIn("DOCSTRING_MISSING", _codes(findings))

    def test_overload_is_skipped(self):
        findings, _ = _validate(
            '''
            """Module."""
            from typing import overload

            @overload
            def run(value: int) -> int: ...

            def run(value):
                """Run.

                Args:
                    value: Input value.

                Returns:
                    The value.
                """
                return value
            '''
        )

        self.assertNotIn("DOCSTRING_MISSING", _codes(findings))


if __name__ == "__main__":
    unittest.main()
