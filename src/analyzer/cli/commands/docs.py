"""Docs command implementation."""

import argparse

from ...docs_commands import handle_docs_validate
from ..base import BaseCommand


class DocsCommand(BaseCommand):
    """Command group for documentation validation."""

    @property
    def name(self) -> str:
        """Command name."""
        return "docs"

    @property
    def help(self) -> str:
        """Command help text."""
        return "Validate docstring structure (Args, Returns, Raises)"

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        """Configure the docs subcommands.

        Args:
            parser: The argument parser for this command.
        """
        subparsers = parser.add_subparsers(dest="docs_command", required=True)
        validate = subparsers.add_parser(
            "validate",
            help="Validate docstrings against signatures and bodies",
        )
        validate.add_argument("project_path", nargs="?", default=".", help="File or project path")
        validate.add_argument(
            "--profile",
            default=None,
            help="Configuration profile from pyproject.toml",
        )
        validate.add_argument(
            "--style",
            choices=["auto", "google", "numpy", "sphinx"],
            default=None,
            help="Expected docstring style (default: profile or auto)",
        )
        validate.add_argument(
            "--strict",
            action=argparse.BooleanOptionalAction,
            default=None,
            help="Exit with code 1 when any finding is reported",
        )
        validate.add_argument(
            "--json",
            action="store_true",
            help="Emit the docs validation JSON envelope",
        )
        validate.add_argument(
            "--include-private",
            action=argparse.BooleanOptionalAction,
            default=None,
            help="Validate private functions and methods",
        )
        validate.add_argument(
            "--skip-short-docstrings",
            action=argparse.BooleanOptionalAction,
            default=None,
            help="Skip docstrings that only contain a summary",
        )
        validate.add_argument(
            "--check-types",
            action=argparse.BooleanOptionalAction,
            default=None,
            help="Compare documented types with signature annotations",
        )
        validate.add_argument(
            "--check-asserts",
            action=argparse.BooleanOptionalAction,
            default=None,
            help="Report undocumented AssertionError from assert statements",
        )
        validate.add_argument(
            "--noqa",
            action=argparse.BooleanOptionalAction,
            default=None,
            help="Honor inline '# noqa: DOCSTRING_*' comments",
        )
        validate.add_argument(
            "--baseline",
            default=None,
            metavar="FILE",
            help="Suppress findings present in a JSON baseline",
        )
        validate.add_argument(
            "--generate-baseline",
            action="store_true",
            help="Write current findings to --baseline and exit",
        )
        validate.add_argument(
            "--auto-regenerate-baseline",
            action=argparse.BooleanOptionalAction,
            default=None,
            help="Remove fixed entries from the baseline",
        )
        validate.add_argument(
            "--ignore-code",
            action="append",
            default=None,
            metavar="CODE",
            help="Ignore a DOCSTRING_* code (repeatable)",
        )
        validate.add_argument(
            "--exclude",
            action="append",
            default=None,
            metavar="PATTERN",
            help="Additional ignore pattern (repeatable/comma-separated; ! re-includes)",
        )

    def execute(self, args: argparse.Namespace) -> int:
        """Execute the docs command.

        Args:
            args: Parsed command-line arguments.

        Returns:
            Process exit code.
        """
        return handle_docs_validate(args)
