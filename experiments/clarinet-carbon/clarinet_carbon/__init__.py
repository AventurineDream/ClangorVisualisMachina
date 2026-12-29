"""Self-contained waveguide clarinet prototype for CVM V2 (#97)."""

from .adapter import ClarinetNote, ClarinetScore, load_score, parse_score_text
from .model import ClarinetParams, synthesize_score

__all__ = [
    "ClarinetNote",
    "ClarinetParams",
    "ClarinetScore",
    "load_score",
    "parse_score_text",
    "synthesize_score",
]
