"""Every part of the Python kit on one screen: `python -m cli_kit`."""
import time

from cli_kit import (
    add_column,
    callout,
    definitions,
    header,
    make_console,
    new_table,
    notes,
    run_stages,
    section_row,
    surface,
    working,
)

DISKS = (
    ("Local", [
        ("nvme0n1", "System and home", 512.1, 388.4, -12.9),
        ("sda", "Photo archive", 2000.4, 1204.0, 34.9),
    ]),
    ("Remote", [
        ("b2:nightly", "Encrypted copies, kept for thirty days", 5000.0, 71.5, 2.1),
    ]),
)


def main() -> None:
    console = make_console(app="cli-kit")
    pause = 0.6 if console.animated else 0
    header(console, "Python demo", "Every part, as a tool would use it.",
           context=("3 disks", "1 remote"))

    with working(console, "Reading the disks"):
        time.sleep(pause)
    run_stages(console, [
        (label, lambda: time.sleep(pause)) for label in ("Compare", "Copy", "Verify")
    ])

    table = new_table()
    add_column(table, "DISK")
    add_column(table, "HOLDS", flexible=True)
    add_column(table, "SIZE GB", justify="right")
    add_column(table, "USED GB", justify="right", style="value")
    add_column(table, "WEEK", justify="right")
    for place, disks in DISKS:
        section_row(table, place, column=1)
        for name, holds, size, used, change in disks:
            style = "warning" if change > 20 else "success" if change < 0 else "muted"
            table.add_row(name, holds, f"{size:,.1f}", f"{used:,.1f}",
                          f"[{style}]{change:+.1f}[/{style}]")
    surface(console, [table, notes("WEEK is the change in the last seven days.")],
            title="Disks")
    surface(console, definitions([("Schedule", "daily at 02:00"), ("Keeps", "30 days")]),
            title="Plan")

    callout(console, "Two disks are copied and checked.", kind="success", title="Done")
    callout(console, "sda grew by 34.9 GB this week.", kind="warning", title="Growth")
    callout(console, "The remote refused one file.", kind="error", title="Upload")
    callout(console, "Next run at 02:00.")


if __name__ == "__main__":
    main()
