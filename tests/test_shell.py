"""ui.sh as a script sees it. Every script runs under `set -euo pipefail`."""
import re
import shutil

import pytest
from terminal import ROOT, Terminal, in_pipe, on_terminal, shell

GUM = shutil.which("gum")
needs_gum = pytest.mark.skipif(not GUM, reason="gum is not installed")


@pytest.fixture
def no_gum(tmp_path):
    """A PATH with the standard tools and no gum."""
    for tool in ("bash", "stty", "sleep", "mktemp", "rm", "tail", "sed", "cat"):
        (tmp_path / tool).symlink_to(shutil.which(tool))
    return {"PATH": str(tmp_path)}


def test_every_public_call_survives_a_strict_script_with_nobody_there():
    # A banner with no rows used to end a `set -e` script outside a terminal.
    result = in_pipe(shell("""
        ui_banner Title Subtitle; ui_banner Title; ui_step Step
        ui_info i; ui_ok o; ui_warn w; ui_dry d; ui_note n; ui_err e
        ui_kv Key value; ui_rule; ui_spin Work true; ui_table < /dev/null
        ui_confirm Go? && echo yes; ui_confirm Go? no || echo no
        echo "input=$(ui_input Name fallback)" "choice=$(ui_choose Which first second)"
        picked=(old); ui_pick Which picked a A on b B off c C on; echo "picked=${picked[*]}"
        ui_pick Which picked a A off; echo "none=${picked[*]:-}"
        ui_pick Which picked; ui_summary "$(date +%s)"; echo reached
    """))
    assert result.returncode == 0, result.stderr
    assert "yes\n" in result.stdout and "no\n" in result.stdout
    assert "input=fallback choice=first" in result.stdout
    assert "picked=a c\nnone=\n" in result.stdout
    assert result.stdout.endswith("reached\n")
    assert result.stderr == "  ✗ e\n"
    assert "\x1b" not in result.stdout


def test_status_lines_keep_later_lines_under_the_text():
    result = in_pipe(shell("ui_ok $'first\\nsecond'"))
    assert result.stdout == "  ✓ first\n    second\n"


def test_warnings_come_back_in_the_summary():
    result = in_pipe(shell('ui_warn "Disk almost full"; ui_summary "$(($(date +%s) - 65))"'))
    assert "! Done in 1m 5s with 1 warning(s):\n  • Disk almost full\n" in result.stdout


def test_steps_are_numbered_when_the_total_is_known():
    result = in_pipe(shell("CK_STEPS=2; ui_step One; ui_step Two"))
    assert "● 1/2  One ─" in result.stdout and "● 2/2  Two ─" in result.stdout


BANNER = """ui_banner "Título 日本語 🚀" "staging · 3 services" Branch main \
Clé "une très longue valeur qui ne tient pas sur une seule ligne d'une fenêtre étroite" \
Path /a/path/with/no/spaces/that/is/longer/than/any/box/can/hold/on/one/line/at/all/really"""


@pytest.mark.parametrize("locale", ["C.UTF-8", "C"])
@pytest.mark.parametrize("cols", [80, 40, 24, 200])
def test_the_banner_is_a_closed_box_at_any_width(cols, locale):
    terminal = on_terminal(shell(BANNER), cols=cols, env={"LC_ALL": locale})
    lines = terminal.text.splitlines()[1:]
    width = min(cols, 80) - 2
    edges = [terminal.screen.buffer[y + 1][width - 1].data for y in range(len(lines))]
    assert lines[0][0] + edges[0] == "╭╮" and lines[-1][0] + edges[-1] == "╰╯"
    assert all(line[0] == "│" for line in lines[1:-1])
    assert all(edge == "│" for edge in edges[1:-1])
    # Nothing is lost by wrapping.
    joined = "".join("".join(line.strip("│").split()) for line in lines)
    assert "surune" in joined or cols == 24
    assert "path/with" in "".join(line.strip("│").strip() for line in lines)


@pytest.mark.parametrize("title", ["Plain", "日本語のステップ", "Cafe\u0301 déjà vu"])
def test_a_step_rule_ends_at_the_same_column_whatever_the_script(title):
    terminal = on_terminal(shell(f'ui_step "{title}"; ui_step x'))
    ends = [max(x for x in range(80) if terminal.screen.buffer[y][x].data == "─")
            for y in (1, 3)]
    assert ends[0] == ends[1] == 77


def test_a_resize_is_noticed():
    terminal = on_terminal(shell("ui_rule =; stty cols 30; ui_rule ="))
    assert [len(line) for line in terminal.text.splitlines()] == [80, 30]


def test_kv_lines_up_with_accents_and_long_keys():
    result = in_pipe(shell("ui_kv Clé un Key deux; ui_kv 'A rather long key' trois Short quatre"))
    assert result.stdout == (
        "  Clé        un\n  Key        deux\n"
        "  A rather long key trois\n  Short             quatre\n")


def test_a_meter_reads_with_and_without_colour():
    script = shell('for p in -5 50 80 95 250; do ui_meter $p 10; echo; done')
    bars = ["─" * 10, "━" * 5 + "─" * 5, "━" * 8 + "─" * 2, "━" * 9 + "─", "━" * 10]
    assert in_pipe(script).stdout.splitlines() == bars
    terminal = on_terminal(script)
    assert terminal.text.splitlines() == bars
    colours = [terminal.screen.buffer[y][0].fg for y in range(1, 4)]
    assert colours == ["a6e3a1", "f9e2af", "f38ba8"]


def test_a_script_can_build_its_own_parts():
    script = shell("""
        ui_status "$CK_C_ACCENT" ▲ $'Deployed\\nto two places'
        ck_cells "${CK_C_OK}日本${CK_RESET}"; echo "$CK_OUT cells"
        ck_pad 日本 6; echo "$CK_OUT|"; ck_fit "a long name" 6; echo "$CK_OUT"
        ck_repeat ab 3; echo "$CK_OUT"; ck_wrap "one two three" 7; echo "${CK_LINES[*]}"
        echo "${#CK_LINES[@]}"
    """)
    terminal = on_terminal(script)
    assert terminal.text.splitlines() == [
        "  ▲ Deployed", "    to two places", "4 cells", "日本  |", "a lon…", "ababab",
        "one two three", "2"]
    assert terminal.colour_of("▲") == "cba6f7"


CSV = 'Name,Note\nweb,"up, mostly"\n日本,"a ""quoted"" word"\n'


def test_a_table_in_a_pipe_is_aligned_and_uncut():
    result = in_pipe(shell("ui_table"), stdin=CSV)
    assert result.stdout == 'Name  Note\nweb   up, mostly\n日本  a "quoted" word\n'


def test_a_table_shrinks_to_the_window():
    script = shell("printf 'Name,Note\\nweb,%s\\n' 'a note that is much too long for this' | ui_table")
    wide = on_terminal(script)
    assert "a note that is much too long for this │" in wide.text
    narrow = on_terminal(script, cols=30)
    lines = narrow.text.splitlines()
    assert {len(line) for line in lines} == {30}
    assert "web" in narrow.text and "…" in narrow.text


def test_a_spinner_runs_functions_and_leaves_one_line():
    script = shell('work() { echo hidden; sleep 0.3; }; ui_spin "Doing it" work')
    assert re.fullmatch(r"  ✓ Doing it \([01]s\)", on_terminal(script).text)
    assert re.fullmatch(r"  → Doing it\n  ✓ Doing it \([01]s\)\n", in_pipe(script).stdout)


def test_a_failed_step_replays_its_output_and_returns_its_code():
    script = shell('bad() { echo "what broke"; return 7; }; ui_spin Step bad || echo "code $?"')
    for text in (on_terminal(script).text, in_pipe(script).stdout + in_pipe(script).stderr):
        assert "✗ Step (exit 7)" in text and "what broke" in text and "code 7" in text


def test_a_long_spinner_title_stays_on_one_line():
    title = "a title much longer than the window it has to be drawn in, by far"
    terminal = Terminal(shell(f'ui_spin "{title}" sleep 0.6'), cols=40)
    terminal.wait_for("…")
    assert len(terminal.text.splitlines()) == 1
    terminal.finish()


@pytest.mark.parametrize("trap", ["", "trap 'echo own trap; exit 9' INT; "])
def test_ctrl_c_cleans_up_before_the_script_ends(tmp_path, trap):
    # An outer shell, as in real use: it prints its prompt the moment the script ends.
    inner = shell(f"{trap}ui_spin Waiting sleep 30; echo not reached")[2]
    outer = 'trap : INT; code=0; bash -c "$INNER" || code=$?; echo "prompt $code"; sleep 0.5'
    terminal = Terminal(["bash", "-c", outer], env={"TMPDIR": str(tmp_path), "INNER": inner})
    terminal.wait_for("Waiting")
    terminal.interrupt()
    text = terminal.finish(timeout=5)
    assert text == ("own trap\nprompt 9" if trap else "prompt 130")
    assert not terminal.screen.cursor.hidden
    assert not list(tmp_path.iterdir())


def test_errors_sent_to_a_file_carry_no_escapes(tmp_path):
    log = tmp_path / "log"
    on_terminal(shell(f'ui_err broken 2> "{log}"'))
    assert log.read_text() == "  ✗ broken\n"


def test_ck_dir_from_another_version_is_not_mixed_in():
    result = in_pipe(shell('echo "$CK_DIR"'), env={"CK_DIR": "/nowhere"})
    assert result.stdout == f"{ROOT}\n"


# --- Prompts -----------------------------------------------------------------

# The dotfiles' own labels: commas in them used to lose the ticks.
PICK = shell("""
picked=()
if ui_pick "What kind of machine?" picked core "Shell, build tools, CLI utilities" on \
    dev "Docker, SDKs" on optional "NVIDIA, ZFS" off; then
    echo "got: ${picked[*]:-nothing}"
else echo cancelled; fi
""")


@needs_gum
def test_picker_starts_with_the_ticked_items_even_with_commas():
    terminal = Terminal(PICK)
    terminal.wait_for("enter submit")
    assert "◉ core" in terminal.text and "◉ dev" in terminal.text
    assert "○ optional" in terminal.text
    terminal.send("\r")
    assert "got: core dev" in terminal.finish()


@needs_gum
def test_picker_toggles_and_cancels():
    terminal = Terminal(PICK)
    terminal.wait_for("enter submit")
    terminal.send("x")
    terminal.wait_for("○ core")
    terminal.send("\r")
    assert "got: dev" in terminal.finish()
    terminal = Terminal(PICK)
    terminal.wait_for("enter submit")
    terminal.send("\x03")
    assert "cancelled" in terminal.finish()


@needs_gum
def test_confirm_and_choose_with_gum():
    terminal = Terminal(shell(
        'ui_confirm "- really?" no && echo sure || echo "not now"; '
        'echo "chose $(ui_choose Which --first second)"'))
    terminal.wait_for("really?")
    terminal.send("\r")
    terminal.wait_for("second")
    terminal.send("\r")
    text = terminal.finish()
    assert "not now" in text and "chose --first" in text


@needs_gum
def test_a_default_that_looks_like_a_flag_is_kept():
    terminal = Terminal(shell('echo "got $(ui_input Flags --dry-run)"'))
    terminal.wait_for("--dry-run")
    terminal.send("\r")
    assert "got --dry-run" in terminal.finish()


def test_a_terminal_without_gum_still_asks(no_gum):
    terminal = Terminal(PICK, env=no_gum)
    terminal.wait_for("q to cancel:")
    assert " 1) [x] core      Shell, build tools, CLI utilities" in terminal.text
    terminal.send("1 3\r")
    terminal.wait_for(" 3) [x] optional")
    terminal.send("\r")
    assert "got: dev optional" in terminal.finish()

    terminal = Terminal(PICK, env=no_gum)
    terminal.wait_for("q to cancel:")
    terminal.send("q\r")
    assert "cancelled" in terminal.finish()


def test_typed_answers_without_gum(no_gum):
    terminal = Terminal(shell(
        'ui_confirm "Go?" no && echo going; name=$(ui_input Name box); '
        'one=$(ui_choose Which red green); echo "$name $one"'), env=no_gum)
    terminal.wait_for("[y/N]")
    terminal.send("y\r")
    terminal.wait_for("Name [box]")
    terminal.send("\r")
    terminal.wait_for("[1]:")
    terminal.send("9\r")
    terminal.wait_for("from 1 to 2")
    terminal.send("2\r")
    text = terminal.finish()
    assert "going" in text and "box green" in text


def test_the_demo_runs_everywhere():
    assert in_pipe(["./demo"]).returncode == 0
    for cols in (80, 40):
        assert on_terminal(["./demo", "--still"], cols=cols).code == 0
