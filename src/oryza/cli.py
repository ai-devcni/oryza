"""Command-line entry point."""

from __future__ import annotations

import argparse

from .app import OryzaApp


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="oryza",
        description="A fast, lightweight web browser for your terminal.",
    )
    parser.add_argument("url", nargs="?", help="URL or search query to open")
    args = parser.parse_args()
    OryzaApp(args.url).run()
