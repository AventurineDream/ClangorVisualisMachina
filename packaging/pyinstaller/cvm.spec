# PyInstaller spec for the portable Linux build (itch.io linux channel).
# Build from the repo root:  uv run --with pyinstaller pyinstaller packaging/pyinstaller/cvm.spec
# onedir (not onefile): butler diffs/patches per-file, and startup avoids
# unpacking a 100+ MB archive on every launch.
import tomllib
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

root = Path(SPECPATH).resolve().parents[1]
# Match the wheel's package-data exactly. collect_data_files alone would
# also sweep in albums/*.html.gz (182 MB of archives the wheel excludes;
# albums download from GitHub Releases at runtime).
datas = [
    (src, dest)
    for src, dest in collect_data_files("clangor_visualis_machina")
    if not src.endswith(".html.gz")
]
# The Commission wizard reads its prompt, the band and visual group docs and the members'
# memory from the wheel's share/clangor-visualis-machina data-files. Bundle the same globs
# under the same path, read from pyproject.toml so the zip can't fall behind the wheel.
_SHARE = "share/clangor-visualis-machina"
_files = tomllib.loads((root / "pyproject.toml").read_text())["tool"]["setuptools"]["data-files"]
for dest, patterns in _files.items():
    if dest.startswith(_SHARE):
        for pattern in patterns:
            matches = sorted(root.glob(pattern))
            if not matches:
                raise SystemExit(f"cvm.spec: data-files pattern {pattern!r} matched nothing")
            datas += [(str(path), dest) for path in matches]

a = Analysis(
    [str(root / "packaging/pyinstaller/cvm_entry.py")],
    pathex=[str(root / "src")],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="cvm",
    debug=False,
    strip=False,
    upx=False,
    console=True,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="cvm",
)
