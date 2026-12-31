#!/usr/bin/env python3
"""Redraw docs/*.svg from the real demos: `uv run docs/screenshots.py`."""
import io
import sys
from pathlib import Path

from rich.console import Console
from rich.style import Style
from rich.terminal_theme import TerminalTheme
from rich.text import Text

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "tests"), str(HERE.parent / "src")]

from cli_kit._theme import FLAVORS  # noqa: E402
from terminal import on_terminal  # noqa: E402


def rgb(colour: str) -> tuple[int, int, int]:
    colour = colour.lstrip("#")
    return int(colour[0:2], 16), int(colour[2:4], 16), int(colour[4:6], 16)


def draw(name: str, title: str, command: list[str], flavor: str, cols: int = 80) -> None:
    terminal = on_terminal(command, cols=cols, rows=70, env={"CK_FLAVOR": flavor})
    screen = Text()
    for y in range(len(terminal.text.splitlines())):
        for x in range(cols):
            cell = terminal.screen.buffer[y][x]
            colour = None if cell.fg == "default" else f"#{cell.fg}"
            screen.append(cell.data, Style(color=colour, bold=cell.bold))
        screen.append("\n")
    palette = FLAVORS[flavor]
    ansi = [rgb(palette[key]) for key in (
        "surface", "red", "green", "yellow", "blue", "mauve", "teal", "text")]
    theme = TerminalTheme(rgb(palette["base"]), rgb(palette["text"]), ansi)
    console = Console(record=True, width=cols, file=io.StringIO(), force_terminal=True,
                      color_system="truecolor")
    console.print(screen, end="", soft_wrap=True)
    path = HERE / f"{name}.svg"
    path.write_text(console.export_svg(title=title, theme=theme, unique_id=name), encoding="utf-8")
    print(f"wrote {path}")


if __name__ == "__main__":
    draw("shell", "./demo", ["./demo", "--still"], "mocha")
    draw("python", "python -m cli_kit", [sys.executable, "-m", "cli_kit"], "mocha")
