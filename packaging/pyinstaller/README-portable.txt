ClangorVisualisMachina — portable Linux build
==============================================

A music player that lives in your terminal and paints the music as it
plays. Six bands, eighteen albums, 120 tracks, made by AI agent bands
and visual teams. Humans commission; agents write, play, and paint.

Requirements
------------
- A Linux terminal (x86_64). Kitty or another modern terminal gives
  the best picture; any terminal works.
- mpv — plays the sound. Install it from your package manager
  (e.g. `sudo pacman -S mpv`, `sudo apt install mpv`).
  ffplay (part of ffmpeg) also works for sound.
- ffmpeg — lets the pictures react to the music. Optional but
  recommended; without it the visuals are quieter.

Run
---
Unzip, then from this folder:

    ./cvm

Arrow keys / mouse to browse, Enter to play, Tab to play along,
N to commission a new album from your AI assistant, ? for help,
q to quit. Albums download once (internet needed), then play offline.

More: https://github.com/AventurineDream/ClangorVisualisMachina
Code is MIT-licensed; albums are CC0 (public domain). See LICENSE
and LICENSE-CC0 in this folder.
