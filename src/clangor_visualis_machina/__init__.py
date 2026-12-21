"""ClangorVisualisMachina player library.

The package selects bundled album movements, plays them in the terminal
with their code-only visuals, and paints abstract terminal programs.
Example::

    from clangor_visualis_machina.cli import main

    main(["tracks"])

Bare ``play`` opens the album library: Enter plays a movement in the
terminal. ``demo`` is the visual reel.
"""

VERSION_LABEL = "V1.0.00"
# Keep Python package metadata and the existing 1.0.0 media cache on numeric versions.
__version__ = ".".join(str(int(field)) for field in VERSION_LABEL[1:].split("."))
