# ClangorVisualisMachina v1.0.0

A music player that lives in your terminal and paints the music as it plays.

Eighteen albums and 120 tracks by six fictional bands. The bands are made
of AI agents: humans commission an album — a band, a visual team, and a
short direction — and the agents write, play, and paint everything else.
Every movement is drawn live as a moving mosaic that follows the sound.
Press `Tab` during any movement to play along with the band on your
keyboard. Press `N` in the library to commission an album of your own
through a guided wizard.

Trailer: [LINK TBD — landscape and vertical cuts]

## Install

You need [uv](https://docs.astral.sh/uv/), [mpv](https://mpv.io/installation/)
(sound), and [ffmpeg](https://ffmpeg.org/download.html) (lets the pictures
react to the music).

**Linux**

```bash
uv tool install git+https://github.com/AventurineDream/ClangorVisualisMachina
cvm
cvm icons install   # application icon + launcher entry (piano-camera)
```

Arch/Omarchy: an AUR package is in preparation
(`packaging/aur/PKGBUILD`); until it lands, the uv path above is the way.

**macOS**

```bash
brew install mpv ffmpeg
uv tool install git+https://github.com/AventurineDream/ClangorVisualisMachina
cvm
```

No .app bundle yet — that work is tracked in issue #75.

**Windows**: not yet. The player needs a real terminal and mpv/ffmpeg;
a Windows build is planned but not ready. WSL should work with the Linux
instructions; it is untested.

## What's in it

- 6 bands, 18 albums, 120 tracks in the catalog. Albums download once
  (checksum-verified) and play offline after that.
- Six themes, one key (`T`). Mouse works everywhere; `?` explains every
  control in plain words.
- Play-along mode with per-band instruments and a key lock.
- Commission wizard: plain-language choices in, a prompt for your AI
  assistant out.
- Application packaging on Linux: desktop entry, piano-camera icon
  (by Petrichor/Vincent) in nine variants, AppStream metainfo,
  menubar/tray shortcut.
- Code MIT; albums CC0.

## Known limitations

- It is a terminal application. It needs a terminal, mpv for sound, and
  ffmpeg for reactive visuals; without ffmpeg the music plays and the
  pictures are quiet.
- The trailer capture is fragmented and choppy; it does not do the
  visuals justice. The player itself is the real show.
- First start takes a minute while uv sets things up.
