"""Scores: the per-track score map, MusicXML exchange with MuseScore, and score views.

This package is the #102 lane (score reader, composition exchange and score-specific UI).
It reads the bundled archive and the album docs, never writes them, and owns no transport:
views take read-only clock readings from the player (`clock.py`).

- `model.py` reads and validates a ``cvm.score-map/1`` document (the shared contract).
- `build.py` makes one from a track doc plus its hash-pinned archive (repository only).
- `tempo.py`, `pitch.py`, `drums.py`, `fretboard.py` and `abc.py` are the music rules.
- `engrave.py` turns notes into measures; `musicxml.py` writes and reads MusicXML;
  `roundtrip.py` compares the two sides; `compose.py` drafts a Studio score from MusicXML.
- `musescore.py` finds, converts with and opens MuseScore; `clock.py` is the player clock feed.
- `views.py` paints the tabs; `tui.py` is the keyboard-driven score view.
"""
