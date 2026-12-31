"""cli_kit as an app sees it: what ends up on screen and in a pipe."""
import io
import os
import subprocess
import sys

import pandas as pd
import pytest
from terminal import ROOT, Terminal, in_pipe, on_terminal

import cli_kit
from cli_kit import (
    add_column,
    callout,
    dataframe_table,
    definitions,
    header,
    make_console,
    new_table,
    notes,
    report,
    run_stages,
    section_row,
    surface,
)


def screen(draw, width=80, **options):
    """What `draw(console)` prints on a plain window of this width."""
    stream = io.StringIO()
    draw(make_console(file=stream, width=width, **options))
    return stream.getvalue()


def script(body):
    return [sys.executable, "-c", f"from cli_kit import *\nconsole = make_console(app='app')\n{body}"]


PRICES = pd.DataFrame([
    {"player": "Alexander-Arnold", "price": 15.0, "points": 1234.5, "change": -0.25, "next": 34.9},
    {"player": "Son", "price": 9.5, "points": 7.0, "change": 12.0, "next": 2.14},
])
COLUMNS = [
    ("player", "PLAYER", "left", str),
    ("price", "PRICE", "right", lambda value: f"£{value:.1f}m"),
    ("points", "POINTS", "right", lambda value: f"{value:,.1f}"),
    ("change", "CHANGE", "right", lambda value: f"{value:+.2f}"),
    ("next", "NEXT", "right", lambda value: f"{value:.2f}"),
]
NUMBERS = {"£15.0m", "1,234.5", "-0.25", "34.90", "£9.5m", "7.0", "+12.00", "2.14"}


def test_a_header_names_the_app_and_its_context():
    out = screen(lambda c: header(c, "Lab", "Compare moves.", context=("GW4", None, "", 8)),
                 app=("FPL", "AI"))
    assert "◆ FPL / AI   Lab\nCompare moves.\nGW4  •  8\n" + "━" * 80 in out


def test_a_section_rule_reaches_the_right_margin():
    for title in ("Report", "日本語"):
        out = screen(lambda c, title=title: surface(c, "body", title=title, caption="why"))
        rule = next(line for line in out.splitlines() if line.startswith(title))
        assert cli_kit._output.cell_len(rule) == 80 and rule.endswith("─")
        assert "\n  body\n" in out and "\n  why\n" in out


@pytest.mark.parametrize("width", range(20, 90, 7))
def test_a_number_is_whole_or_hidden_and_never_cut(width):
    out = screen(lambda c: c.print(dataframe_table(PRICES, COLUMNS)), width=width)
    assert all(len(line.rstrip()) <= width for line in out.splitlines())
    shown, _, hidden = out.partition("Hidden to fit:")
    body = [line for line in shown.splitlines() if line.strip() and "─" not in line][1:]
    words = {word for line in body for word in line.split() if any(c.isdigit() for c in word)}
    assert words <= NUMBERS
    for label in ("PRICE", "POINTS", "CHANGE", "NEXT"):
        assert (label in shown) != (label in hidden)


def test_names_give_way_before_a_column_is_hidden():
    out = screen(lambda c: c.print(dataframe_table(PRICES, COLUMNS)), width=52)
    assert "…" in out and "NEXT" in out and "Hidden" not in out


def test_a_table_in_a_surface_fits_the_window():
    out = screen(lambda c: surface(c, dataframe_table(PRICES, COLUMNS), title="T"), width=50)
    assert max(len(line.rstrip()) for line in out.splitlines()) <= 50
    # One blank line between the heading and the column labels.
    lines = [line.strip() for line in out.splitlines()]
    heading = next(i for i, line in enumerate(lines) if line.startswith("T ─"))
    assert lines[heading + 1] == "" and lines[heading + 2].startswith("PLAYER")


def test_a_pipe_gets_every_column_at_full_width():
    body = ("t = new_table(caption='c')\n"
            "for i in range(30): add_column(t, f'COLUMN{i}', flexible=i == 0)\n"
            "t.add_row('a name that is quite long', *[f'{i}.25' for i in range(29)])\n"
            "surface(console, t, title='Wide')\nconsole.print(t)")
    result = in_pipe(script(body))
    rows = [line for line in result.stdout.splitlines() if "a name that is quite long" in line]
    assert len(rows) == 2 and all("28.25" in row for row in rows)
    assert "Hidden" not in result.stdout and "\x1b" not in result.stdout


def test_table_parts():
    table = new_table(title="Prices", caption="In pounds")
    add_column(table, "CODE")
    add_column(table, "NAME", flexible=True)
    section_row(table, "Forwards", column=1)
    table.add_row("1", "[bold]Son[/bold]")
    out = screen(lambda c: c.print(table))
    assert out.startswith("Prices\n") and "In pounds" in out
    assert "Forwards" in out and "1      Son" in out
    frame = dataframe_table(PRICES, [*COLUMNS[:1], ("gone", "GONE", "right", str)], max_rows=1)
    out = screen(lambda c: c.print(frame))
    assert "  -" in out and "Son" not in out


def test_definitions_notes_and_reports():
    out = screen(lambda c: c.print(definitions([("Keeps", 30), ("Longer label", "x")])))
    assert "Keeps         30" in out and "Longer label  x" in out
    out = screen(lambda c: c.print(notes("one two three", "four")), width=8)
    assert [line.strip() for line in out.splitlines()] == ["one two", "three", "four"]
    out = screen(lambda c: report(c, "TOTALS\n  a [b] 72.0%\n- item\n\n", title="Manager"))
    assert "  TOTALS\n    a [b] 72.0%\n  - item\n" in out


def test_callouts_hang_under_their_text_and_print_markup_as_is():
    out = screen(lambda c: callout(c, "x" * 20 + " [draft] " + "y" * 20, kind="success", title="Ok"),
                 width=40)
    assert out.startswith("\n✓  Ok · xxx") and "\n   " in out and "[draft]" in out
    marks = {"warning": "!", "error": "✗", "info": "→"}
    for kind, mark in marks.items():
        assert f"\n{mark}  hello" in screen(lambda c, kind=kind: callout(c, "hello", kind=kind))


def test_stages_run_in_order_and_return_results():
    order = []
    results = []

    def draw(console):
        results.extend(run_stages(console, [
            ("Load [x]", lambda: order.append("load") or 1),
            ("Score", lambda: order.append("score") or 2),
        ]))
        assert run_stages(console, []) == []

    assert "Complete" in screen(draw)
    assert order == ["load", "score"] and results == [1, 2]


def test_a_spinner_shows_on_a_terminal_and_leaves_nothing():
    body = ("import time\nwith working(console, 'Reading [draft]'): time.sleep(0.5)\nprint('end')")
    terminal = Terminal(script(body))
    terminal.wait_for("Reading [draft]")
    assert terminal.finish() == "end" and not terminal.screen.cursor.hidden
    for env in ({}, {"FORCE_COLOR": "1"}):
        assert in_pipe(script(body), env=env).stdout == "end\n"
    assert on_terminal(script(body), env={"CK_PLAIN": "1"}).raw == "end\r\n"


@pytest.mark.parametrize("env", [{}, {"FORCE_COLOR": "1"}], ids=["default", "force-colour"])
def test_redirected_output_holds_no_frames_of_a_running_spinner(env):
    body = """
import io, time
from contextlib import redirect_stdout

def captured():
    with redirect_stdout(io.StringIO()) as output:
        print('result line')
        time.sleep(0.5)
    return output.getvalue()

with working(console, 'Fitting'):
    time.sleep(0.2)
    spinner = captured()
stages = run_stages(console, [('Scoring', lambda: time.sleep(0.2)), ('Saving', captured)])
print([spinner, stages[1]])
"""
    terminal = on_terminal(script(body), env=env)
    assert terminal.text == "['result line\\n', 'result line\\n']"
    # Both were moving on the terminal until the output was redirected.
    assert "Fitting" in terminal.raw and "Scoring" in terminal.raw


def test_an_app_keeps_its_brand_over_the_user_settings():
    body = "console = make_console(app='app', accent='#00ff87', styles={'muted': '#9295a5'})\n" \
           "header(console, 'Title', 'quiet')"
    terminal = on_terminal(script(body), env={"CK_ACCENT": "#89b4fa", "CK_FLAVOR": "frappe"})
    assert terminal.colour_of("app") == "00ff87"
    assert terminal.colour_of("quiet") == "9295a5"


def test_an_app_adds_its_own_message_kinds_and_styles():
    body = ("console = make_console(kinds={'deploy': ('▲', 'deploy')}, "
            "styles={'deploy': 'bold peach'}, accent='teal')\n"
            "callout(console, 'is live', kind='deploy', title='Site')\n"
            "callout(console, 'still works', kind='nobody defined this')\n"
            "callout(console, 'as before', kind='success')\nheader(console, 'Title')")
    terminal = on_terminal(script(body), env={"CK_FLAVOR": "frappe"})
    assert terminal.colour_of("▲") == "ef9f76" and "▲  Site · is live" in terminal.text
    assert "→  still works" in terminal.text and "✓  as before" in terminal.text
    assert terminal.colour_of("◆") == "81c8be"


def test_importing_the_kit_costs_no_more_than_rich_itself():
    """Short commands pay for every import, so the slow ones wait for a use."""
    probe = ("import sys, cli_kit; cli_kit.make_console(); "
             "print(*(m for m in ('pandas', 'rich.progress', 'rich.live', 'rich.markdown', "
             "'json', 'asyncio') if m in sys.modules))")
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    result = subprocess.run([sys.executable, "-c", probe], env=env,
                            capture_output=True, text=True, check=True)
    assert result.stdout.strip() == ""


def test_the_demo_fits_a_window_and_a_pipe():
    demo = [sys.executable, "-m", "cli_kit"]
    assert in_pipe(demo).returncode == 0
    for cols in (80, 50):
        terminal = on_terminal(demo, cols=cols)
        assert terminal.code == 0 and "2,000.4" in terminal.text
