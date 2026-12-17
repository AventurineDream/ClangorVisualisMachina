#!/bin/bash
# Build the portable Linux zip for itch.io (linux channel).
# Run from the repo root on Linux x86_64. Output: dist/clangor-visualis-machina-linux-x86_64.zip
set -euo pipefail
export TMPDIR="${TMPDIR:-$HOME/.cache}"
rm -rf build/pyinstaller dist/cvm dist/clangor-visualis-machina-linux dist/clangor-visualis-machina-linux-x86_64.zip
uv run --with pyinstaller pyinstaller --noconfirm --workpath build/pyinstaller --distpath dist packaging/pyinstaller/cvm.spec
stage=dist/clangor-visualis-machina-linux
mkdir -p "$stage"
cp -a dist/cvm/. "$stage/"
cp packaging/pyinstaller/README-portable.txt "$stage/README.txt"
cp LICENSE LICENSE-CC0 "$stage/"
(cd dist && zip -qr clangor-visualis-machina-linux-x86_64.zip clangor-visualis-machina-linux)
sha256sum dist/clangor-visualis-machina-linux-x86_64.zip
