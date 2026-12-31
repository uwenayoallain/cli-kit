"""Headers, sections and messages. Nothing is boxed: a rule marks a new block."""
from __future__ import annotations

from collections.abc import Iterable

from rich.cells import cell_len
from rich.console import Console, ConsoleOptions, Group, RenderableType, RenderResult
from rich.segment import Segment
from rich.table import Table
from rich.text import Text

from ._console import KINDS
from ._table import KitTable
from ._theme import MARKS


class _Indent:
    """Two columns in from the heading. Unlike `rich.padding`, it never cuts."""

    def __init__(self, body: RenderableType) -> None:
        self.body = body

    def __rich_console__(self, console: Console, options: ConsoleOptions) -> RenderResult:
        inner = options.update(max_width=max(options.max_width - 2, 1))
        for line in Segment.split_lines(console.render(self.body, inner)):
            if any(segment.text.strip() for segment in line):
                yield Segment("  ")
            yield from line
            yield Segment.line()


def header(
    console: Console,
    title: str,
    subtitle: str = "",
    *,
    context: Iterable[object] = (),
) -> None:
    """A compact command header: app name, title, subtitle, context, rule.

    `context` is short facts such as "GW4" or "staging"; empty ones are skipped.
    """
    line = Text()
    line.append(f"{MARKS['app']} ", style="accent")
    for index, word in enumerate(getattr(console, "app", ())):
        if index:
            line.append(" / ", style="muted")
        line.append(word, style="brand.alt" if index % 2 else "brand")
    if len(line) > 2:
        line.append("   ")
    line.append(title, style="heading")

    body: list[RenderableType] = [Text(""), line]
    if subtitle:
        body.append(Text(subtitle, style="muted"))
    facts = [str(item) for item in context if item is not None and str(item)]
    if facts:
        body.append(Text(f"  {MARKS['bullet']}  ", style="rule").join(
            Text(fact, style="value") for fact in facts
        ))
    body.append(Text("━" * console.width, style="rule"))
    console.print(Group(*body))


def surface(
    console: Console,
    body: RenderableType | list[RenderableType],
    *,
    title: str,
    caption: str | None = None,
    border_style: str = "brand",
) -> None:
    """A titled section around any renderable, usually a table.

    `border_style` colours the heading: "warning" or "error" marks the section.
    """
    parts = list(body) if isinstance(body, list) else [body]
    if caption:
        parts += [Text(""), Text(caption, style="muted")]
    heading = Text(title, style=border_style)
    fill = console.width - cell_len(title) - 1
    if fill > 0:
        heading.append(" " + "─" * fill, style=f"not bold {console.get_style('rule')}")
    # A table without a title already starts with a blank line of its own.
    if not (parts and isinstance(parts[0], KitTable) and not parts[0].title):
        parts.insert(0, Text(""))
    console.print(Group(Text(""), heading, _Indent(Group(*parts))))


def report(
    console: Console,
    text: str,
    *,
    title: str = "Result",
    caption: str | None = None,
    border_style: str = "brand",
) -> None:
    """A section around text a formatter already laid out.

    Lines in capitals become headings, warnings and bullets are coloured, and
    the words stay as they are.
    """
    styled = Text("\n").join(
        Text(line, style=_line_style(line.strip())) for line in text.rstrip().splitlines()
    )
    surface(console, styled, title=title, caption=caption, border_style=border_style)


def _line_style(line: str) -> str:
    if line.isupper() and len(line) < 64:
        return "brand.alt"
    if line.startswith(("!", "warning:", "Warning:", "Important:", "UNAVAILABLE")):
        return "warning"
    if line.startswith(("-", MARKS["bullet"])):
        return "muted"
    return ""


def callout(
    console: Console,
    message: str,
    *,
    kind: str = "info",
    title: str | None = None,
) -> None:
    """One message with its mark: success, warning, error, info or an app's own.

    A kind nobody defined prints as info: a message is never worth a crash.
    """
    kinds = getattr(console, "kinds", KINDS)
    mark, style = kinds.get(kind, kinds["info"])
    body = Text()
    if title:
        body.append(title, style=style)
        body.append(" · ", style="rule")
    body.append(message)
    # A grid, so a message that wraps hangs under itself, not under the mark.
    line = Table.grid(padding=(0, 2))
    line.add_column(no_wrap=True, style=style)
    line.add_column(overflow="fold")
    line.add_row(mark, body)
    console.print(Group(Text(""), line))


def notes(*lines: str) -> Text:
    """Footnotes: quiet prose that wraps between words."""
    return Text("\n".join(lines), style="muted")
