"""Record, label and sing with a concatenative voicebank (docs/decisions/0008-sung-parts.md).

A voicebank is a folder of WAV recordings plus an ``oto.ini`` per pitch layer. The tools here make
the recording list and guide tracks, check takes, draft the labels, and resynthesize sung notes for
Studio with pitch-synchronous overlap-add. Everything is numpy and scipy, and deterministic.
"""
