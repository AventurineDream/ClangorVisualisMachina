"""Run the play-along synthesizer in its own process, writing PCM to an audio sink.

Synthesis runs in a child Python process so the terminal renderer never holds
its interpreter lock while a block is due. The parent sends one JSON object per
line on the child's stdin and reads one status line back (``ready`` or
``error``) on its stdout. The child paces itself by the monotonic clock: it
keeps about two blocks (11 ms) ahead of real time, so a key press reaches the
speakers after at most a block plus the sink's own buffer.

Sinks are tried in order of latency: PipeWire's ``pw-cat``, PulseAudio's
``pacat``, ALSA's ``aplay``, then ``ffplay``. Each receives raw 48 kHz stereo
16-bit samples on its stdin and never sees the terminal: its output goes to
/dev/null so it cannot draw over the picture. ``CVM_PLAYALONG_SINK`` may name
one sink, ``null`` (synthesize and discard) or ``file:PATH`` (write raw PCM).

Protocol (parent to child), one JSON object per line:
    {"op": "patches", "patches": [...]}       instruments, from Patch.to_json
    {"op": "on", "id": 7, "patch": 0, "midi": 60, "vel": 0.6, "t": 123.4}
    {"op": "off", "id": 7}
    {"op": "expr", "tone": 0.2, "vibrato": 1, "bend": 0, "space": "room"}
    {"op": "tempo", "bpm": 96}
    {"op": "release"}   release every note naturally
    {"op": "silence"}   stop everything now
    {"op": "quit"}
``t`` is the parent's monotonic clock; a note-on that waited longer than
`_STALE_S` (a stalled pipe or a slow start) is dropped instead of sounding late.
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections import deque
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, BinaryIO

import numpy as np

from .patches import Patch
from .synth import BLOCK, MAX_VOICES, RATE, SPACES, VIBRATO_LEVELS, Synth

_LEAD_S = 2 * BLOCK / RATE
# Rendering may use this share of each block's time before the engine sheds
# ringing tails, and must fall below the lower share before it takes them back.
_BUSY, _EASY = 0.6, 0.3
_MIN_VOICES = 6
_STALE_S = 0.25
_PROBE_S = 0.25  # A sink that exits this soon after its first samples cannot play.
_F_SETPIPE_SZ = 1031  # Linux fcntl: shrink the pipe so it cannot hide latency.
SINK_ENV = "CVM_PLAYALONG_SINK"


def sink_commands(rate: int = RATE) -> list[tuple[str, list[str]]]:
    """Return ``(name, argv)`` for each installed sink, lowest latency first.

    Args:
        rate: Sample rate in Hz.

    Returns:
        Only sinks whose executable is on PATH.
    """
    candidates = [
        (
            "pw-cat",
            [
                "pw-cat",
                "--playback",
                "--raw",
                f"--rate={rate}",
                "--channels=2",
                "--format=s16",
                "--latency=256",
                "--media-role=Music",
                "-",
            ],
        ),
        (
            "pacat",
            [
                "pacat",
                "--playback",
                "--raw",
                "--format=s16le",
                f"--rate={rate}",
                "--channels=2",
                "--latency-msec=20",
                "--client-name=clangor-visualis-machina",
                "--stream-name=play-along",
            ],
        ),
        (
            "aplay",
            ["aplay", "-q", "-t", "raw", "-f", "S16_LE", "-r", str(rate), "-c", "2", "-B", "30000"],
        ),
        (
            "ffplay",
            [
                "ffplay",
                "-hide_banner",
                "-loglevel",
                "quiet",
                "-nodisp",
                "-fflags",
                "nobuffer",
                "-flags",
                "low_delay",
                "-probesize",
                "32",
                "-analyzeduration",
                "0",
                "-f",
                "s16le",
                "-ar",
                str(rate),
                "-ac",
                "2",
                "-i",
                "-",
            ],
        ),
    ]
    return [(name, argv) for name, argv in candidates if shutil.which(argv[0])]


class _Sink:
    """A byte destination for PCM: a sink process, a file, or nothing."""

    def __init__(self, name: str, stream: BinaryIO | None, proc: subprocess.Popen | None):
        self.name, self.stream, self.proc = name, stream, proc

    def write(self, data: bytes) -> None:
        if self.stream is not None:
            self.stream.write(data)
            self.stream.flush()

    def alive(self) -> bool:
        return self.proc is None or self.proc.poll() is None

    def close(self) -> None:
        with contextlib.suppress(OSError):
            if self.stream is not None:
                self.stream.close()
        if self.proc is not None:
            try:
                self.proc.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()


def _launch(name: str, argv: Sequence[str]) -> _Sink | None:
    """Start a sink, feed it a moment of silence, and keep it only if it stays up."""
    try:
        proc = subprocess.Popen(
            list(argv),
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError:
        return None
    assert proc.stdin is not None
    with contextlib.suppress(OSError):
        fcntl.fcntl(proc.stdin.fileno(), _F_SETPIPE_SZ, 4096)
    sink = _Sink(name, proc.stdin, proc)
    try:
        sink.write(bytes(4 * int(RATE * 0.03)))
        deadline = time.monotonic() + _PROBE_S
        while time.monotonic() < deadline and proc.poll() is None:
            time.sleep(0.02)
    except OSError:
        pass
    if proc.poll() is not None:
        sink.close()
        return None
    return sink


def open_sink(choice: str | None = None) -> _Sink:
    """Open the requested sink, or the first installed one that starts.

    Args:
        choice: ``null``, ``file:PATH``, a sink name, or None for the first that works.

    Returns:
        An open sink.

    Raises:
        RuntimeError: No sink could start; the message says what to install.
    """
    if choice == "null":
        return _Sink("null", None, None)
    if choice and choice.startswith("file:"):
        return _Sink("file", Path(choice[5:]).open("wb"), None)
    for name, argv in sink_commands():
        if choice and name != choice:
            continue
        sink = _launch(name, argv)
        if sink is not None:
            return sink
    wanted = f"{choice} " if choice else ""
    raise RuntimeError(
        f"no {wanted}audio output for play-along: install pw-cat (PipeWire), pacat or aplay"
    )


def _to_pcm(block: np.ndarray) -> bytes:
    return (np.clip(block, -1.0, 1.0) * 32767.0).astype("<i2").tobytes()


class Engine:
    """Apply parent events to a `Synth` and render paced blocks to a sink.

    Args:
        sink: Destination for PCM.
        clock: Monotonic clock in seconds; tests inject one.
        paced: Wait for real time between blocks; tests render as fast as possible.
    """

    def __init__(
        self, sink: _Sink, *, clock: Callable[[], float] = time.monotonic, paced: bool = True
    ):
        self.sink = sink
        self.clock = clock
        self.paced = paced
        self.synth = Synth()
        self.patches: list[Patch] = []
        self.events: deque[dict[str, Any]] = deque()
        self.wake = threading.Event()
        self.running = True
        self.load = 0.0  # smoothed share of real time spent rendering

    def push(self, event: dict[str, Any]) -> None:
        """Queue one event from the reader thread."""
        self.events.append(event)
        self.wake.set()

    def apply(self, event: dict[str, Any]) -> None:
        """Apply one protocol event; malformed events are ignored, never fatal."""
        op = event.get("op")
        try:
            if op == "on":
                if self.clock() - float(event.get("t", self.clock())) > _STALE_S:
                    return
                patch = self.patches[int(event["patch"])]
                velocity = min(1.0, max(0.01, float(event["vel"])))
                self.synth.note_on(int(event["id"]), patch, float(event["midi"]), velocity)
            elif op == "off":
                self.synth.note_off(int(event["id"]))
            elif op == "patches":
                self.patches = [Patch.from_json(row) for row in event["patches"]]
            elif op == "expr":
                expression = self.synth.expression
                expression.tone = min(1.0, max(-1.0, float(event.get("tone", expression.tone))))
                vibrato = int(event.get("vibrato", expression.vibrato))
                expression.vibrato = min(len(VIBRATO_LEVELS) - 1, max(0, vibrato))
                expression.bend = min(2.0, max(-2.0, float(event.get("bend", expression.bend))))
                space = str(event.get("space", expression.space))
                expression.space = space if space in SPACES else expression.space
            elif op == "tempo":
                self.synth.set_tempo(min(300.0, max(30.0, float(event["bpm"]))))
            elif op == "release":
                self.synth.all_off()
            elif op == "silence":
                self.synth.silence()
            elif op == "quit":
                self.running = False
        except (KeyError, IndexError, TypeError, ValueError):
            pass

    def step(self) -> None:
        """Apply queued events, then render and write one block."""
        while self.events:
            self.apply(self.events.popleft())
        if self.running:
            started = time.perf_counter()
            block = self.synth.render(BLOCK)
            self._pace((time.perf_counter() - started) / (BLOCK / RATE))
            self.sink.write(_to_pcm(block))

    def _pace(self, share: float) -> None:
        """Shed ringing voices when rendering nears real time; restore them when it eases.

        A machine too slow for every voice loses its quietest tails instead of
        the whole sound stuttering.
        """
        self.load += (share - self.load) * 0.1
        synth = self.synth
        if self.load > _BUSY and synth.max_voices > _MIN_VOICES:
            synth.max_voices = max(_MIN_VOICES, min(synth.max_voices, synth.active) - 2)
            synth.enforce_cap()
            self.load = _BUSY * 0.8  # give the lighter mix time to show
        elif self.load < _EASY and synth.max_voices < MAX_VOICES:
            synth.max_voices += 1

    def run(self) -> None:
        """Render until quit; re-anchor the clock after a stall instead of rushing."""
        block_s = BLOCK / RATE
        start = self.clock()
        written = 0
        while self.running:
            if self.paced:
                due = start + written * block_s - _LEAD_S
                now = self.clock()
                if now < due:
                    # Events wake the wait early so controls apply at once; the
                    # next block still waits for its due time.
                    self.wake.wait(due - now)
                    self.wake.clear()
                    while self.events:
                        self.apply(self.events.popleft())
                    continue
                if now - due > 0.1:
                    # Suspended or starved: count again from now rather than
                    # racing to fill a gap the listener has already heard.
                    start = now - written * block_s + _LEAD_S
            self.step()
            written += 1


def _read_events(engine: Engine, stream: BinaryIO) -> None:
    for line in stream:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            engine.push(event)
    engine.push({"op": "quit"})


def main(argv: Sequence[str] | None = None) -> int:
    """Child-process entry point; see the module docstring for the protocol."""
    del argv
    status = sys.stdout
    try:
        sink = open_sink(os.environ.get(SINK_ENV) or None)
    except (RuntimeError, OSError) as error:
        status.write(json.dumps({"error": str(error)}) + "\n")
        status.flush()
        return 1
    engine = Engine(sink)
    status.write(json.dumps({"ready": sink.name}) + "\n")
    status.flush()
    reader = threading.Thread(
        target=_read_events, args=(engine, sys.stdin.buffer), name="cvm-events", daemon=True
    )
    reader.start()
    try:
        engine.run()
    except (BrokenPipeError, OSError) as error:
        with contextlib.suppress(OSError):
            status.write(json.dumps({"error": f"audio output stopped: {error}"}) + "\n")
            status.flush()
        return 1
    finally:
        sink.close()
    return 0


class EngineClient:
    """Parent-side handle on the synthesizer process.

    Starting is asynchronous: `status` is ``starting`` until the child reports
    ``ready`` or an error. Sending never blocks the caller for long and never
    raises; a dead child turns `status` into its error and drops events.

    Args:
        python: Interpreter for the child; defaults to this one.
        env: Extra environment for the child, such as `SINK_ENV`.
    """

    def __init__(self, *, python: str | None = None, env: dict[str, str] | None = None) -> None:
        self.status = "starting"
        self.sink = ""
        self._lock = threading.Lock()
        try:
            self._proc: subprocess.Popen | None = subprocess.Popen(
                [python or sys.executable, "-m", "clangor_visualis_machina.playalong.engine"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
                env={**os.environ, **(env or {})},
            )
        except OSError as error:
            self._proc = None
            self.status = f"play-along audio could not start: {error}"
            return
        threading.Thread(target=self._watch, name="cvm-engine-status", daemon=True).start()

    @property
    def ready(self) -> bool:
        """Whether notes sent now will sound."""
        return self.status == "ready"

    @property
    def failed(self) -> bool:
        """Whether the child reported an error or exited."""
        return self.status not in ("starting", "ready")

    def _watch(self) -> None:
        proc = self._proc
        assert proc is not None and proc.stdout is not None
        for line in proc.stdout:
            try:
                message = json.loads(line)
            except ValueError:
                continue
            if "ready" in message:
                self.sink = str(message["ready"])
                self.status = "ready"
            elif "error" in message:
                self.status = str(message["error"])
        if not self.failed:
            self.status = "play-along audio stopped"

    def send(self, event: dict[str, Any]) -> None:
        """Send one protocol event; errors mark the client failed instead of raising."""
        proc = self._proc
        if proc is None or proc.stdin is None or self.failed:
            return
        data = (json.dumps(event, separators=(",", ":")) + "\n").encode()
        with self._lock:
            try:
                proc.stdin.write(data)
                proc.stdin.flush()
            except (BrokenPipeError, OSError, ValueError):
                self.status = "play-along audio stopped"

    def close(self) -> None:
        """Ask the child to quit, then make sure it is gone."""
        proc, self._proc = self._proc, None
        if proc is None:
            return
        with self._lock, contextlib.suppress(OSError, ValueError):
            if proc.stdin is not None:
                proc.stdin.write(b'{"op":"quit"}\n')
                proc.stdin.close()
        try:
            proc.wait(timeout=1.0)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        if proc.stdout is not None:
            with contextlib.suppress(OSError):
                proc.stdout.close()


if __name__ == "__main__":
    raise SystemExit(main())
