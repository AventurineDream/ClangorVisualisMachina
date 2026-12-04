import os
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

from clangor_visualis_machina.cli import main


def test_distribution_exposes_cvm_without_shadowing_watch():
    metadata = Path(__file__).resolve().parents[1] / "pyproject.toml"
    scripts = tomllib.loads(metadata.read_text(encoding="utf-8"))["project"]["scripts"]
    assert scripts["cvm"] == "clangor_visualis_machina.cli:main"
    assert "watch" not in scripts


@pytest.mark.parametrize("shell", ["bash", "zsh", "fish"])
def test_shell_wrapper_forwards_arguments(shell, tmp_path, capsys):
    assert main(["shell-init", shell]) == 0
    shell_code = capsys.readouterr().out
    binary = shutil.which(shell)
    if not binary:
        pytest.skip(f"{shell} is unavailable")
    for command in ("cvm", "watch"):
        script = tmp_path / command
        script.write_text(f"#!/bin/sh\nprintf '%s\\n' {command} \"$@\"\n", encoding="utf-8")
        script.chmod(0o755)
    init = tmp_path / "init"
    init.write_text(shell_code, encoding="utf-8")
    args = [binary, "--no-config"] if shell == "fish" else [binary]
    if shell != "fish":
        args += ["-u"]
    result = subprocess.run(
        [*args, "-c", f'source "{init}"; watch music --theme "two words"; watch -n 1 date; watch'],
        env={**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"},
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.splitlines() == [
        "cvm",
        "--theme",
        "two words",
        "watch",
        "-n",
        "1",
        "date",
        "watch",
    ]
