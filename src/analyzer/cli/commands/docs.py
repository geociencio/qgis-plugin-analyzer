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
            "--style",
            choices=["auto", "google", "numpy", "sphinx"],
            default="auto",
            help="Expected docstring style (default: auto)",
        )
        validate.add_argument(
            "--strict",
            action="store_true",
            help="Exit with code 1 when any finding is reported",
        )
        validate.add_argument(
            "--json",
            action="store_true",
            help="Emit the docs validation JSON envelope",
        )
        validate.add_argument(
            "--include-private",
            action="store_true",
            help="Validate private functions and methods",
        )
        validate.add_argument(
            "--skip-short-docstrings",
            action="store_true",
            help="Skip docstrings that only contain a summary",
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
