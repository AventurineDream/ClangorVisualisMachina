# Portable builds (PyInstaller)

`build-linux-zip.sh` builds the itch.io Linux channel zip from the
repo root:

```bash
bash packaging/pyinstaller/build-linux-zip.sh
# -> dist/clangor-visualis-machina-linux-x86_64.zip
```

- onedir layout: `cvm` executable plus `_internal/`; butler patches
  per-file between uploads, and startup doesn't unpack an archive.
- PyInstaller is a build-only tool (`uv run --with pyinstaller`),
  not a runtime dependency.
- mpv and ffmpeg are **not** bundled (size + licensing); they are a
  documented requirement in the zip's README.txt. The player already
  errors plainly ("no audio player found; install mpv or ffplay")
  and reports quiet visuals without ffmpeg.
- Windows/macOS channels: same spec shape, built on those OSes
  (GitHub Actions windows runner; macOS via issue #75). Not yet done.
