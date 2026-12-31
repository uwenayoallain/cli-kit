"""The console: colours, the settings shared with ui.sh, and the width rule."""
from __future__ import annotations

import os
import re
import sys
from collections.abc import Iterable, Mapping
from typing import Any

from rich.console import Console
from rich.theme import Theme

from ._theme import ALIASES, DEFAULT, FLAVORS, MARKS, ROLES

#: The message kinds of `callout`: a mark and the style that colours it.
KINDS = {
    "success": (MARKS["ok"], "success"),
    "warning": (MARKS["warn"], "warning"),
    "error": (MARKS["err"], "error"),
    "info": (MARKS["info"], "info"),
}


def wants_colour(stream: Any, env: Mapping[str, str] | None = None) -> bool:
    """Colour only for a person at a terminal who has not asked for plain text.

    The same rule as `ui.sh`; `tests/settings.json` holds both to it.
    """
    env = os.environ if env is None else env
    if env.get("NO_COLOR") or env.get("CK_PLAIN") or env.get("TERM") == "dumb":
        return False
    if env.get("FORCE_COLOR", "0") not in ("", "0"):
        return True
    return _is_terminal(stream)


def _is_terminal(stream: Any) -> bool:
    try:
        return bool(stream.isatty())
    except (AttributeError, ValueError):  # not a stream, or already closed
        return False


def palette(env: Mapping[str, str] | None = None) -> dict[str, str]:
    """The colours of the flavor `CK_FLAVOR` picks, by name."""
    name = (os.environ if env is None else env).get("CK_FLAVOR", "")
    return FLAVORS.get(ALIASES.get(name, name), FLAVORS[DEFAULT])


def default_styles(
    accent: str | None = None, env: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """The style names every helper uses, in the chosen flavor.

    Every role in theme.json is a style of the same name. The ones listed here
    add weight, or a second name an app can change on its own.

    `accent` is an app's own colour and wins over the user's `CK_ACCENT`: a
    brand is part of what the app is, the variable is a default for the rest.
    """
    env = os.environ if env is None else env
    colours = palette(env)
    role = {name: colours[colour] for name, colour in ROLES.items()}
    if accent is None and re.fullmatch(r"#[0-9a-fA-F]{6}", env.get("CK_ACCENT", "")):
        accent = env["CK_ACCENT"]
    accent = _in_palette(accent, colours) if accent else role["accent"]
    return {
        **role,
        "brand": f"bold {accent}",
        "brand.alt": f"bold {role['title']}",
        "accent": f"bold {accent}",
        # No colour: white on a light terminal would be invisible.
        "heading": "bold",
        "success": f"bold {role['ok']}",
        "info": f"bold {role['info']}",
        "warning": f"bold {role['warn']}",
        "error": f"bold {role['err']}",
        "value": f"bold {role['value']}",
        # Every second table row. Off, because a fixed background is only
        # readable on the terminal colours it was picked for.
        "stripe": "",
    }


def _in_palette(style: str, colours: Mapping[str, str]) -> str:
    """`bold peach on surface` with the flavor's own peach and surface."""
    return " ".join(colours.get(word, word) for word in style.split())


class KitConsole(Console):
    """A Rich console that knows its app, its message kinds and its edge."""

    def __init__(
        self,
        *,
        app: str | Iterable[str] = (),
        kinds: Mapping[str, tuple[str, str]] | None = None,
        **kwargs: Any,
    ) -> None:
        stream = kwargs.get("file") or (sys.stderr if kwargs.get("stderr") else sys.stdout)
        terminal = _is_terminal(stream)
        # Set before Rich's own __init__, which already asks `is_terminal`.
        self._follow_output = terminal and "force_terminal" not in kwargs
        if "force_terminal" not in kwargs:
            kwargs["force_terminal"] = wants_colour(stream)
            if kwargs["force_terminal"] and not terminal:  # FORCE_COLOR
                kwargs.setdefault("color_system", "truecolor")
        super().__init__(**kwargs)
        self.app = (app,) if isinstance(app, str) else tuple(app)
        self.kinds = {**KINDS, **(kinds or {})}
        #: False in a pipe or a file: a table there keeps its full width, since
        #: there is no window for it to overflow.
        self.bounded = terminal or "width" in kwargs
        #: Spinners and moving bars, never in a pipe even under FORCE_COLOR.
        self.animated = terminal and self.is_terminal

    @property
    def is_terminal(self) -> bool:
        """False too while a terminal's output is redirected, `redirect_stdout` say.

        Rich asks before it draws each frame of a spinner. The answer it was
        forced to, here or by FORCE_COLOR, would send the frames to the redirect.
        """
        return super().is_terminal and (not self._follow_output or _is_terminal(self.file))

    def print(self, *objects: Any, crop: bool | None = None, **kwargs: Any) -> None:
        super().print(*objects, crop=self.bounded if crop is None else crop, **kwargs)


def make_console(
    *,
    app: str | Iterable[str] = (),
    accent: str | None = None,
    styles: Mapping[str, str] | None = None,
    kinds: Mapping[str, tuple[str, str]] | None = None,
    **kwargs: Any,
) -> KitConsole:
    """The app's console. Other arguments go to `rich.console.Console`.

    `app` is the name `header` shows, one string or several joined by a slash.
    `styles` replaces or adds named styles (see `default_styles`); a style may
    name a palette colour, "bold peach", and so follow the flavor.
    `kinds` adds message kinds for `callout`: {"deploy": ("▲", "brand")}.

    Build it in the process that prints: colour is decided here, once.
    """
    colours = palette()
    own = {name: _in_palette(style, colours) for name, style in (styles or {}).items()}
    theme = Theme({**default_styles(accent), **own})
    kwargs.setdefault("highlight", False)
    return KitConsole(app=app, kinds=kinds, theme=theme, **kwargs)
