"""One source, and one meaning for the settings, in every language."""
import json
import re
import shutil
import subprocess
import sys

import pytest
from terminal import ROOT, in_pipe, on_terminal, shell

SETTINGS = json.loads((ROOT / "tests/settings.json").read_text(encoding="utf-8"))
PYTHON = [sys.executable, "-c", "from cli_kit import *; "
          "make_console(app='brand').print('[brand]brand[/brand]')"]
TOOLS = {"shell": shell('ui_step brand'), "python": PYTHON}


def generate(*args):
    return subprocess.run([sys.executable, ROOT / "generate", *args],
                          capture_output=True, text=True)


def test_the_generated_files_match_theme_json():
    result = generate("--check")
    assert result.returncode == 0, result.stderr


def test_a_copy_in_another_repository_can_be_written_and_checked(tmp_path):
    copy = tmp_path / "theme.ts"
    assert generate("--check", str(copy)).returncode == 1
    assert generate(str(copy)).returncode == 0
    assert generate("--check", str(copy)).returncode == 0
    copy.write_text(copy.read_text().replace("#cba6f7", "#ffffff"))
    stale = generate("--check", str(copy))
    assert stale.returncode == 1 and str(copy) in stale.stderr


@pytest.fixture
def fork(tmp_path):
    """A copy of the kit whose theme.json a test may edit."""
    for name in ("generate", "theme.json", "theme.sh", "ui.sh"):
        shutil.copy(ROOT / name, tmp_path / name)
    shutil.copytree(ROOT / "src", tmp_path / "src",
                    ignore=shutil.ignore_patterns("__pycache__"))

    def edit(change):
        theme = json.loads((tmp_path / "theme.json").read_text(encoding="utf-8"))
        change(theme)
        (tmp_path / "theme.json").write_text(json.dumps(theme), encoding="utf-8")
        return subprocess.run([sys.executable, tmp_path / "generate"],
                              capture_output=True, text=True)
    return tmp_path, edit


def test_a_flavor_role_mark_and_spinner_are_added_in_theme_json_alone(fork):
    kit, edit = fork

    def change(theme):
        theme["flavors"]["dusk"] = theme["flavors"]["mocha"] | {"mauve": "#112233", "peach": "#445566"}
        theme["aliases"]["evening"] = "dusk"
        theme["roles"]["deploy"] = "peach"
        theme["marks"]["deploy"] = "▲"
        theme["spinner"] = ["-", "+"]

    assert edit(change).returncode == 0
    env = {"CK_FLAVOR": "evening"}
    in_shell = on_terminal(
        ["bash", "-c", f'set -eu; . "{kit}/ui.sh"; ui_status "$CK_C_DEPLOY" "$CK_MARK_DEPLOY" up; '
         'echo "${CK_C_ACCENT}brand"; echo "${CK_SPINNER[*]}"'], env=env)
    in_python = on_terminal(
        [sys.executable, "-c", f"import sys; sys.path.insert(0, {str(kit / 'src')!r})\n"
         "from cli_kit import *\nfrom cli_kit._progress import _spinner\n"
         "from rich.spinner import Spinner\nc = make_console()\n"
         "c.print(f'[deploy]{MARKS[\"deploy\"]}[/deploy] up')\nc.print('[brand]brand[/brand]')\n"
         "c.print(*Spinner(_spinner()).frames)"], env=env)
    for terminal in (in_shell, in_python):
        assert terminal.colour_of("▲") == "445566"
        assert terminal.colour_of("brand") == "112233"
        assert "- +" in terminal.text
    assert 'deploy: "peach"' in (kit / "theme.ts").read_text(encoding="utf-8")


@pytest.mark.parametrize(("change", "message"), [
    (lambda theme: theme["flavors"]["latte"].pop("sky"), "flavor latte: sky"),
    (lambda theme: theme["roles"].update(ok="gren"), "role ok: there is no colour gren"),
    (lambda theme: theme["aliases"].update(x="y"), "alias x: there is no flavor y"),
])
def test_a_mistake_in_theme_json_is_named_and_writes_nothing(fork, change, message):
    kit, edit = fork
    result = edit(change)
    assert result.returncode == 1 and message in result.stderr
    assert not (kit / "palette.sh").exists()


@pytest.mark.parametrize("tool", TOOLS)
@pytest.mark.parametrize("case", SETTINGS["cases"], ids=lambda c: f"{c['env']}{c['terminal']}")
def test_when_output_is_coloured(tool, case):
    if case["terminal"]:
        output = on_terminal(TOOLS[tool], env=case["env"]).raw
    else:
        output = in_pipe(TOOLS[tool], env=case["env"]).stdout
    assert ("\x1b[" in output) is case["colour"]


@pytest.mark.parametrize("tool", TOOLS)
@pytest.mark.parametrize("case", SETTINGS["accents"], ids=lambda c: str(c["env"]))
def test_the_accent(tool, case):
    script = shell('printf "%s\\n" "$CK_C_ACCENT""brand"') if tool == "shell" else TOOLS[tool]
    terminal = on_terminal(script, env=case["env"])
    assert "#" + terminal.colour_of("brand") == case["accent"]


def test_the_examples_in_the_guide_run():
    guide = (ROOT / "docs/extending.md").read_text(encoding="utf-8")
    bash = "\n".join(re.findall(r"```bash\n(.*?)```", guide, re.S))
    python = "\n".join(re.findall(r"```python\n(.*?)```", guide, re.S))
    text = on_terminal(shell(bash)).text
    assert "▲ Site is live" in text
    web, database = [line for line in text.splitlines() if ".." in line]
    assert web.startswith("  web ...") and database.endswith(" down")
    terminal = on_terminal([sys.executable, "-c", python])
    assert terminal.code == 0, terminal.text
    assert "▲  Shipped · The site is live." in terminal.text
    assert "  ✓  Tests\n  ◌  Release notes" in terminal.text


@pytest.mark.skipif(not shutil.which("shellcheck"), reason="shellcheck is not installed")
def test_shellcheck_is_clean():
    result = subprocess.run(
        ["shellcheck", "-x", "ui.sh", "theme.sh", "palette.sh", "demo", "install-gum"],
        cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout
