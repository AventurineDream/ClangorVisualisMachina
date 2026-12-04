"""Emit an opt-in shell function for launching CVM via watch music."""

import argparse
import os
from pathlib import Path

_POSIX = """watch() {
    if [ "${1-}" = "music" ]; then
        shift
        command cvm "$@"
    else
        command watch "$@"
    fi
}"""

_FISH = """function watch
    if set -q argv[1]; and test "$argv[1]" = music
        command cvm $argv[2..-1]
    else
        command watch $argv
    end
end"""

_SCRIPTS = {"bash": _POSIX, "zsh": _POSIX, "fish": _FISH}


def shell_init(argv: list[str]) -> int:
    """Print shell code for the user to source in the current shell."""
    shell = Path(os.environ.get("SHELL", "")).name
    parser = argparse.ArgumentParser(prog="cvm shell-init", description=__doc__)
    parser.add_argument("shell", nargs="?", choices=tuple(_SCRIPTS))
    args = parser.parse_args(argv)
    print(_SCRIPTS[args.shell or (shell if shell in _SCRIPTS else "bash")])
    return 0
