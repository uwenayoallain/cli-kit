"""Run a command in a real pseudo-terminal and read the screen it leaves.

pyte is the terminal: it applies cursor moves, erases and colours, so a test
sees what a person would, not the escape codes that got it there.
"""
from __future__ import annotations

import codecs
import fcntl
import os
import pty
import select
import shutil
import signal
import struct
import subprocess
import termios
import time
from pathlib import Path

import pyte

ROOT = Path(__file__).resolve().parent.parent
SETSID = shutil.which("setsid") or "setsid"

#: What a run starts from, so the caller's own settings never change a result.
BASE_ENV = {
    key: value for key, value in os.environ.items()
    if key not in {
        "NO_COLOR", "FORCE_COLOR", "CK_PLAIN", "CK_FLAVOR", "CK_ACCENT", "CK_DIR",
        "CK_STEPS", "COLUMNS", "LINES", "TTY_COMPATIBLE", "TTY_INTERACTIVE",
    }
} | {"TERM": "xterm-256color", "COLORTERM": "truecolor", "LC_ALL": "C.UTF-8"}


class Terminal:
    """One command on a terminal of its own."""

    def __init__(self, command: list[str], *, cols: int = 80, rows: int = 60,
                 env: dict[str, str] | None = None, cwd: Path = ROOT) -> None:
        self.screen = pyte.Screen(cols, rows)
        self._stream = pyte.Stream(self.screen)
        self._decode = codecs.getincrementaldecoder("utf-8")("replace").decode
        self.raw = ""
        self._fd, end = pty.openpty()
        # The size is set before the command starts, so it cannot miss it.
        fcntl.ioctl(end, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        # setsid gives it a session and this terminal, without a fork of our own.
        self._process = subprocess.Popen(
            [SETSID, "--ctty", *command], stdin=end, stdout=end, stderr=end,
            cwd=cwd, env=BASE_ENV | (env or {}),
        )
        os.close(end)
        self.code: int | None = None

    def _read(self, wait: float) -> bool:
        """Feed what has arrived to the screen; False once the command is done."""
        if not select.select([self._fd], [], [], wait)[0]:
            return True
        try:
            data = os.read(self._fd, 65536)
        except OSError:
            data = b""
        text = self._decode(data)
        self.raw += text
        self._stream.feed(text)
        # gum asks the terminal about itself and waits a while for the answer.
        if "\x1b[6n" in text:
            os.write(self._fd, b"\x1b[1;1R")
        return bool(data)

    def wait_for(self, text: str, timeout: float = 10) -> None:
        deadline = time.monotonic() + timeout
        while text not in self.text:
            if time.monotonic() > deadline or not self._read(0.1):
                raise AssertionError(f"{text!r} never appeared in:\n{self.text}")

    def send(self, keys: str) -> None:
        os.write(self._fd, keys.encode())

    def interrupt(self) -> None:
        """Ctrl-C, whatever mode the terminal is in."""
        os.killpg(os.tcgetpgrp(self._fd), signal.SIGINT)

    def finish(self, timeout: float = 20) -> str:
        """Read to the end, note the exit code, and return the screen."""
        deadline = time.monotonic() + timeout
        while self._read(0.1):
            if time.monotonic() > deadline:
                os.killpg(self._process.pid, signal.SIGKILL)
                raise AssertionError(f"still running after {timeout}s:\n{self.text}")
        self.code = self._process.wait(5)
        os.close(self._fd)
        return self.text

    @property
    def text(self) -> str:
        return "\n".join(line.rstrip() for line in self.screen.display).rstrip()

    def colour_of(self, text: str) -> str:
        """The colour, as rrggbb, that `text` starts with on screen."""
        for y, line in enumerate(self.screen.display):
            if text in line:
                return self.screen.buffer[y][line.index(text)].fg
        raise AssertionError(f"{text!r} is not on screen:\n{self.text}")


def on_terminal(command: list[str], **options) -> Terminal:
    """A command that needs no typing, run to its end."""
    terminal = Terminal(command, **options)
    terminal.finish()
    return terminal


def in_pipe(command: list[str], *, env: dict[str, str] | None = None,
            stdin: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command, input=stdin, capture_output=True, text=True, cwd=ROOT,
        env=BASE_ENV | (env or {}), timeout=30, start_new_session=True,
    )


def shell(script: str) -> list[str]:
    """A strict script using the kit, the way the dotfiles write theirs."""
    return ["bash", "-c", f'set -euo pipefail\n. "{ROOT}/ui.sh"\n{script}']
