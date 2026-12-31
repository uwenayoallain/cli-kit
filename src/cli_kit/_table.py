"""Tables whose numbers are never cut."""
from __future__ import annotations

import copy
from collections.abc import Callable, Iterable
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from rich import box
from rich.console import Console, ConsoleOptions, RenderResult
from rich.table import Table
from rich.text import Text

if TYPE_CHECKING:  # slow to import, and only names a type here
    import pandas as pd

#: A flexible column gives up width down to this many cells, no further.
_FLEXIBLE_FLOOR = 8


class KitTable(Table):
    """A Rich table that hides whole columns instead of cropping numbers.

    When a table is wider than the terminal, Rich first narrows the columns
    that may wrap and then crops all of them, which turns 34.9 into 34. Here
    flexible columns narrow first, and if that is not enough the rightmost
    columns are left out and named under the table. In a pipe there is no edge,
    so nothing is narrowed at all.
    """

    def __rich_console__(self, console: Console, options: ConsoleOptions) -> RenderResult:
        if self.title:
            yield _annotation(self.title, "heading")
        table, hidden, width = self._fitted(console, options)
        yield from Table.__rich_console__(table, console, options.update(max_width=width))
        if hidden:
            yield Text(f"Hidden to fit: {', '.join(hidden)}", style="muted")
        if self.caption:
            yield _annotation(self.caption, "muted")

    def _fitted(
        self, console: Console, options: ConsoleOptions,
    ) -> tuple[KitTable, list[str], int]:
        """A copy with its column widths decided, the labels left out, its width."""
        roomy = options.update(max_width=100_000)
        padding = [self._get_padding_width(index) for index in range(len(self.columns))]
        widths = [
            max(self._measure_column(console, roomy, column).maximum - pad, 1)
            for column, pad in zip(self.columns, padding, strict=True)
        ]
        floors = [
            width if column.no_wrap else min(width, _FLEXIBLE_FLOOR)
            for column, width in zip(self.columns, widths, strict=True)
        ]
        edges = self._extra_width - len(self.columns)

        def total(sizes: list[int], count: int) -> int:
            return sum(sizes[:count]) + sum(padding[:count]) + count + edges

        count = len(widths)
        if getattr(console, "bounded", True):
            while count > 1 and total(floors, count) > options.max_width:
                count -= 1
            while (excess := total(widths, count) - options.max_width) > 0:
                # Take from the widest until it is level with the next one.
                spare = sorted(
                    (index for index in range(count) if widths[index] > floors[index]),
                    key=widths.__getitem__, reverse=True,
                )
                if not spare:
                    break  # one fixed column wider than the terminal
                widest = spare[0]
                level = widths[spare[1]] if len(spare) > 1 else 0
                widths[widest] = max(
                    floors[widest], widths[widest] - excess, min(level, widths[widest] - 1),
                )

        fitted = copy.copy(self)
        fitted.title = fitted.caption = None
        fitted.columns = [
            replace(column, _index=index, width=widths[index])
            for index, column in enumerate(self.columns[:count])
        ]
        hidden = [_plain(column.header) for column in self.columns[count:]]
        return fitted, [label for label in hidden if label], total(widths, count)


def _annotation(text: Any, style: str) -> Any:
    return Text.from_markup(text, style=style) if isinstance(text, str) else text


def _plain(header: Any) -> str:
    return Text.from_markup(header).plain if isinstance(header, str) else str(header)


def new_table(*, title: str | None = None, caption: str | None = None) -> KitTable:
    """An empty table in the one visual language: a hairline under the header."""
    return KitTable(
        title=title,
        caption=caption,
        box=box.SIMPLE,
        header_style="brand.alt",
        border_style="rule",
        row_styles=("", "stripe"),
        pad_edge=False,
    )


def add_column(
    table: Table,
    label: str,
    *,
    justify: str = "left",
    flexible: bool = False,
    style: str = "",
) -> None:
    """Add a column. Only a `flexible` one, prose or a name, may lose width.

    Everything else (prices, points, codes) shows whole or not at all.
    """
    table.add_column(
        label,
        justify=justify,  # type: ignore[arg-type]
        style=style,
        no_wrap=not flexible,
        overflow="ellipsis" if flexible else "crop",
    )


def section_row(table: Table, label: str, *, column: int = 0) -> None:
    """A labelled divider that groups the rows under it.

    Put the label in a wide `column`: it widens whichever one it lands in.
    """
    table.add_section()
    cells: list[Any] = [""] * len(table.columns)
    cells[column] = Text(label, style="brand.alt")
    table.add_row(*cells)


def dataframe_table(
    frame: pd.DataFrame,
    columns: list[tuple[str, str, str, Callable[[Any], str]]],
    *,
    title: str | None = None,
    caption: str | None = None,
    max_rows: int | None = None,
    flexible: Iterable[str] = (),
) -> KitTable:
    """A pandas dataframe as a table: `columns` is (key, label, justify, format).

    `flexible` names the source columns that may be shortened; by default the
    first one, which is normally the label. A key the frame lacks shows "-".
    """
    table = new_table(title=title, caption=caption)
    flex = set(flexible) or {key for key, *_ in columns[:1]}
    for key, label, justify, _ in columns:
        add_column(table, label, justify=justify, flexible=key in flex)
    data = frame.head(max_rows) if max_rows is not None else frame
    for _, row in data.iterrows():
        table.add_row(*[
            formatter(row[key]) if key in row else "-"
            for key, _, _, formatter in columns
        ])
    return table


def definitions(pairs: Iterable[tuple[str, object]]) -> Table:
    """A borderless label and value block, for status summaries."""
    table = Table(box=None, show_header=False, pad_edge=False)
    table.add_column(style="muted", no_wrap=True)
    table.add_column(style="value", overflow="fold")
    for label, value in pairs:
        table.add_row(label, str(value))
    return table

