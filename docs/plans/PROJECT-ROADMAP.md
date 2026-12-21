# ClangorVisualisMachina

Subtitle: Agentically crafted A/V experiences in your terminal with a community-driven library of bands and albums.

## Project direction

Build a reusable creative recipe and player tools for making audio-visual band worlds. The project repository remains public throughout. Public storytelling can wait until the process is refined and there is more to show.

## Roadmap

Done: each band has terminal-friendly interpretations of its visuals, and the CLI player is built around them (ten albums in this local working tree: eight established A-01/A-02 players plus the user-authorized Coupon Seance and Drowning Collective A-03 albums).

1. Continue the planned sequence through all 16 albums.
2. Once the process is refined, open-source the reusable recipe and tell the project story.

The established public release scope is the four completed A-01 albums plus the four A-02 albums recorded in ADR 0002: *The Forest Has a Pocket* (Nurse Log), *The Shape That Stays* (Drowning Collective), *Buy One, Haunt One Free* (Coupon Seance), and *Instruments for Measuring Dusk* (Quiet Machinery). Coupon Seance A-03, *More Room to Move*, and Drowning Collective A-03, *Buoyant*, are local player additions authorized by Aven on 2026-11-28 and 2026-11-29; merge remains publication and cover approval. The working tree therefore has ten albums and 63 movements. Bundled media is CC0 and code is MIT-licensed; other band details, in-progress albums, source sessions, and stems stay outside the release.

## CLI invitation and contribution policy

The CLI can become the creator-facing path where fans make new bands and albums under their own labels for publication. This creative invitation is separate from contributions to the project code.

Code contributions are closed by default: communicate before opening a PR, and proceed only if the project owner is interested. Forks and independent experimentation are welcome; the project owner directs the main branch. See `CONTRIBUTING.md`.

## Play along

Done: `Tab` during native playback opens play-along, where a listener improvises on the computer keyboard over any album ([ADR 0007](../decisions/0007-play-along.md)). Every band has five play-along instruments chosen to sit beside its members, listed in its band doc and defined in `src/clangor_visualis_machina/playalong/instruments/`; a key lock follows each movement's key; and each visual group's scenes answer the listener's notes in the group's own look. The band/album spec, templates, validator and school prompt require both for new bands and visual groups.

Next, MIDI keyboard input. The performer already turns key events into notes, so a MIDI port can feed it note-ons, note-offs, velocity and pitch bend directly. The [RtMidi spike](../spikes/2026-11-21-rtmidi-omarchy.md) found that `python-rtmidi` builds on Omarchy and loops notes over ALSA and JACK virtual ports without root. No hardware controller has been tested, and input latency through a controller is unmeasured; it would add the project's first compiled optional dependency.

## Technical references

- [RtMidi: cross-platform real-time MIDI input and output](https://github.com/thestk/rtmidi)
