"""One terminal look for Python tools, on Rich. The shell half is ui.sh.

    console = make_console(app="backup")
    header(console, "Nightly run", "Three disks", context=("local", "2 TB"))
    with working(console, "Reading the disks"):
        ...
    surface(console, table, title="Disks")
    callout(console, "Everything is copied.", kind="success", title="Done")

Output is plain, still and full width in a pipe, so the same command works for
a person, `grep` and CI. `python -m cli_kit` shows every part.
"""
from ._console import KitConsole, default_styles, make_console, palette, wants_colour
from ._output import callout, header, notes, report, surface
from ._progress import progress_callback, run_stages, workflow_progress, working
from ._table import (
    KitTable,
    add_column,
    dataframe_table,
    definitions,
    new_table,
    section_row,
)
from ._theme import MARKS

__all__ = [
    "MARKS",
    "KitConsole",
    "KitTable",
    "add_column",
    "callout",
    "dataframe_table",
    "default_styles",
    "definitions",
    "header",
    "make_console",
    "new_table",
    "notes",
    "palette",
    "progress_callback",
    "report",
    "run_stages",
    "section_row",
    "surface",
    "wants_colour",
    "workflow_progress",
    "working",
]
