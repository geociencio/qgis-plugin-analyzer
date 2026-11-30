"""Tests for the native docstring parser."""

import inspect
import unittest

from analyzer.docstrings.parser import detect_style, parse_docstring


def _sections(doc: str) -> dict[str, dict[str, str]]:
    document = parse_docstring(inspect.cleandoc(doc))
    return {section.kind: section.entries for section in document.sections}


class TestDocstringParser(unittest.TestCase):
    def test_google_sections(self):
        doc = """Summary.

        Args:
            first: First value.
            second (int): Second value.

        Returns:
            int: Result.

        Raises:
            ValueError: Invalid input.
        """

        document = parse_docstring(inspect.cleandoc(doc))

        self.assertEqual(document.style, "google")
        self.assertEqual(set(_sections(doc)["args"]), {"first", "second"})
        self.assertEqual(_sections(doc)["args"]["second"].type_hint, "int")
        self.assertIn("return", _sections(doc)["returns"])
        self.assertIn("ValueError", _sections(doc)["raises"])

    def test_numpy_sections(self):
        doc = """Summary.

        Parameters
        ----------
        value : int
            The value.

        Returns
        -------
        int
            The result.

        Raises
        ------
        ValueError
            Invalid input.
        """

        document = parse_docstring(inspect.cleandoc(doc))

        self.assertEqual(document.style, "numpy")
        self.assertEqual(set(_sections(doc)["args"]), {"value"})
        self.assertEqual(_sections(doc)["args"]["value"].type_hint, "int")
        self.assertIn("ValueError", _sections(doc)["raises"])

    def test_sphinx_sections(self):
        doc = """Summary.

        :param value: The value.
        :type value: int
        :returns: The result.
        :rtype: int
        :raises ValueError: Invalid input.
        """

        document = parse_docstring(inspect.cleandoc(doc))

        self.assertEqual(document.style, "sphinx")
        self.assertEqual(set(_sections(doc)["args"]), {"value"})
        self.assertEqual(_sections(doc)["args"]["value"].type_hint, "int")
        self.assertIn("return", _sections(doc)["returns"])
        self.assertIn("ValueError", _sections(doc)["raises"])

    def test_style_detection_requires_colon_for_google(self):
        doc = """Parameters
        ----------
        value : int
        """

        self.assertEqual(detect_style(inspect.cleandoc(doc)), "numpy")

    def test_mixed_styles_are_unknown(self):
        doc = """Summary.

        Args:
            value: A value.

        Parameters
        ----------
        value : int
        """

        self.assertEqual(detect_style(inspect.cleandoc(doc)), "unknown")

    def test_empty_docstring(self):
        document = parse_docstring("")

        self.assertEqual(document.style, "unknown")
        self.assertEqual(document.sections, [])

    def test_explicit_style(self):
        document = parse_docstring(":param value: A value.", style="sphinx")

        self.assertEqual(document.style, "sphinx")


if __name__ == "__main__":
    unittest.main()
