"""PyInstaller entry point: same main() as the `cvm` console script."""

from clangor_visualis_machina.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
