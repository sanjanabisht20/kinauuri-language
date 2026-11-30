"""Module entrypoint allowing ``python -m kinnauri`` execution."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
