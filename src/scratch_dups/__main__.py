"""Allow running the package via `python -m scratch_dups`."""

from .cli import main_cli

if __name__ == "__main__":
    raise SystemExit(main_cli())
