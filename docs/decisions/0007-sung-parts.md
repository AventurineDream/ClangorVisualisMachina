# 0007 — Sing through owner-recorded voicebanks

## Status

Accepted 2026-12-09. Lifts the instrumental-only rule of 2026-11-18 (spec §1.1) for bands that sing.

## Context

Aven asked whether OpenVPI's DiffSinger could let band members sing. Its code is Apache-2.0, but its
pretrained vocoders are CC BY-NC-SA 4.0, every third-party voicebank carries its own terms, and it needs
PyTorch with `numpy<2`, which conflicts with this project's `numpy>=2`. None of that fits a CC0 catalog or
a numpy/scipy Studio. Aven offered to record her own voice, which removes the licensing question: the
voice owner sets the terms.

`pyworld` (the WORLD vocoder) was considered for resynthesis. Its current release imports
`pkg_resources`, so it only works with `setuptools<81` pinned at runtime, and it would be the
project's only compiled audio dependency.

## Decision

Sing in two stages.

1. **Now: a concatenative CVVC voicebank.** Aven sings a generated recording list (70 lines for English
   ARPAbet) against click-and-pitch guides. `cvm voice` checks the takes and drafts UTAU-format
   `oto.ini` labels from the guide's beat grid, which any oto editor can refine. Studio sings `vocals`
   notes by choosing attack, CV, VC and release samples per syllable and resynthesizing them with
   numpy TD-PSOLA: new pitch and length, formants kept, plus an optional formant shift so one
   voicebank can give several personas distinct voices. No new dependency; renders stay deterministic.
2. **Later: a neural voice.** Aven records songs; a DiffSinger model is trained on them outside this
   repository. `cvm voice ds` already exports a score's sung part as DiffSinger `.ds` input, with the
   same ARPAbet phonemes, so scores written now carry over.

Voicebank recordings live outside the repository. A public card in `voicebanks/` records the
singer, their consent, the terms for renders and samples, and a SHA-256 of the recordings and labels;
renders record the hash they sang with. The validator allows voice parts only on bands and albums
marked `instrumental = false`, requires every `vocals` credit to name a carded voicebank, and lets only
test albums use a voicebank whose renders may not be CC0.

## Consequences

- Agents compose lyrics and sung lines but cannot add voices; only Aven adds voicebanks.
- CI cannot re-render a sung album unless it can reach the voicebank. Publishing the recordings, or
  giving CI a private copy, is Aven's decision; until then, sung albums are rendered and verified
  locally, and the album-submission check fails for them in CI rather than skipping them silently.
- Quality is at the level of a classic CVVC voicebank: intelligible and in tune, with audible joins
  and limited range around each recorded pitch layer. Extra pitch layers and hand-checked labels improve
  it; the neural stage is the path to natural singing.
- Consonant clusters beyond one onset or coda consonant are assembled from other samples and are the
  weakest part of the sound.
