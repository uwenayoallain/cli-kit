"""Spinners and progress. `rich.progress` is imported when one is first used."""
from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from typing import TYPE_CHECKING

from rich.console import Console
from rich.text import Text

from ._theme import SPINNER

if TYPE_CHECKING:
    from rich.progress import Progress, TaskID


def _spinner() -> str:
    """The name Rich knows the frames in theme.json by."""
    from rich.spinner import SPINNERS

    SPINNERS["cli-kit"] = {"interval": 80, "frames": SPINNER}
    return "cli-kit"


@contextmanager
def working(console: Console, message: str) -> Iterator[None]:
    """A spinner while the block runs. Silent where nothing can move."""
    if not getattr(console, "animated", console.is_terminal):
        yield
        return
    with console.status(
        Text(message, style="brand.alt"), spinner=_spinner(), spinner_style="accent",
    ):
        yield


def workflow_progress(console: Console) -> Progress:
    """A progress display for work with a known number of steps."""
    from rich.progress import (
        BarColumn,
        MofNCompleteColumn,
        Progress,
        SpinnerColumn,
        TaskProgressColumn,
        TextColumn,
        TimeElapsedColumn,
    )

    animated = getattr(console, "animated", console.is_terminal)
    return Progress(
        SpinnerColumn(spinner_name=_spinner(), style="accent"),
        TextColumn("{task.description}", style="heading", markup=False),
        BarColumn(complete_style="brand", finished_style="brand", pulse_style="brand.alt"),
        MofNCompleteColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console,
        transient=animated,
        expand=True,
    )


def run_stages(
    console: Console, stages: Sequence[tuple[str, Callable[[], object]]],
) -> list[object]:
    """Run named stages in order behind one bar, and return their results."""
    results: list[object] = []
    if not stages:
        return results
    with workflow_progress(console) as progress:
        task = progress.add_task(stages[0][0], total=len(stages))
        for label, operation in stages:
            progress.update(task, description=label)
            results.append(operation())
            progress.advance(task)
        progress.update(task, description="Complete")
    return results


def progress_callback(progress: Progress, task_id: TaskID) -> Callable[..., None]:
    """Turn a `(current, total, detail)` callback into updates of one task."""
    def update(current: int, total: int, detail: str = "") -> None:
        progress.update(
            task_id, total=total, completed=current, description=detail or "Processing",
        )

    return update
