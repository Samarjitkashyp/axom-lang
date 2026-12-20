"""Enable `python -m axom ...` CLI execution (including `python -m axom lsp`)."""

from axom.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
