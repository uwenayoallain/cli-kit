# cli-kit

One look for my command-line tools, in bash and in Python: Catppuccin colours,
one accent, the same marks, and plain text the moment nobody is watching.

![The shell kit: a banner, status lines, a spinner's result and a table](docs/shell.svg)

![The Python kit: a header, a table of numbers and four kinds of message](docs/python.svg)

See it live with `./demo` (bash) and `uv run python -m cli_kit` (Python).

## Shell

```bash
. ~/projects/personal/cli-kit/ui.sh

ui_banner "Deploy" "staging · 3 services" "Branch" "main"
ui_step "Build"
ui_spin "Compiling" make build           # spinner, then ✓/✗ with the elapsed time
ui_ok "Built"; ui_warn "Cache was cold"  # warnings are repeated by ui_summary
ui_confirm "Ship it?" && ui_info "Shipping"
picked=(); ui_pick "Targets" picked web "Frontend" on api "Backend" on
printf 'Name,State\nweb,up\napi,up\n' | ui_table
ui_summary "$started"
```

| Group | Calls |
|---|---|
| Status | `ui_info` `ui_ok` `ui_warn` `ui_err` `ui_dry` `ui_note` `ui_status` |
| Layout | `ui_banner` `ui_step` `ui_kv` `ui_rule` `ui_meter` `ui_summary` |
| Prompts | `ui_confirm` `ui_input` `ui_choose` `ui_pick` |
| Work | `ui_spin` (a program or one of the script's functions) `ui_table` |

It needs bash 4.3 or newer and is safe under `set -euo pipefail`. Only the
prompts use [gum](https://github.com/charmbracelet/gum); `./install-gum` gets it
without root. `theme.sh` also exports `GUM_*` defaults, so a bare `gum choose`
is themed too.

## Python

```python
from cli_kit import add_column, callout, header, make_console, new_table, surface

console = make_console(app="backup")                    # or app=("FPL", "AI")
header(console, "Nightly run", "Three disks", context=("local", "2 TB"))

table = new_table()
add_column(table, "DISK", flexible=True)                # may shorten or wrap
add_column(table, "USED GB", justify="right")           # whole, or not at all
table.add_row("Photo archive", "1,204.0")
surface(console, table, title="Disks")
callout(console, "Everything is copied.", kind="success", title="Done")
```

| Group | Calls |
|---|---|
| Console | `make_console` `default_styles` `palette` `wants_colour` `MARKS` |
| Sections | `header` `surface` `report` `callout` `notes` |
| Tables | `new_table` `add_column` `section_row` `dataframe_table` `definitions` |
| Work | `working` `run_stages` `workflow_progress` `progress_callback` |

**Numbers are never cut.** In a narrow window flexible columns shorten first,
then whole columns are left out from the right and named under the table. In a
pipe there is no edge, so every column prints in full.

**An app can keep its own brand:** `make_console(accent="#00ff87")`,
`styles={...}` for any style, `kinds={...}` for its own messages. The spacing
and rules stay the same.

To add it to a project: `uv add git+https://github.com/uwenayoallain/cli-kit`.
Where git is not installed, such as a slim Docker image, name a commit instead:

```bash
uv add "cli-kit @ https://github.com/uwenayoallain/cli-kit/archive/<commit>.tar.gz"
```

## Settings

They mean the same in every language.

| Variable | Effect |
|---|---|
| `CK_FLAVOR` | `mocha` (default), `frappe`, or `latte` for a light terminal |
| `CK_ACCENT` | `#rrggbb` instead of mauve; an app's own accent wins |
| `CK_PLAIN=1`, `NO_COLOR=1`, `TERM=dumb` | plain text, no animation |
| `FORCE_COLOR=1` | colour in a pipe, for example into `less -R` |

With no terminal, output is plain and prompts take their default (`ui_pick`
returns the items marked `on`), so a script runs unattended. At a terminal
without gum or without colour, prompts ask for a typed answer.

## Make it yours

`theme.json` holds every colour, role and mark, and `./generate` writes the
bash, Python and TypeScript copies from it. A flavor, a mark or a new meaning
for a colour is one line there. Scripts and apps can add their own status lines,
messages and layouts on the same toolkit: see
[docs/extending.md](docs/extending.md).

A tool in another repository keeps a copy: `./generate path/to/theme.ts` updates
it, and `./generate --check path/to/theme.ts` fails if it has drifted.

[docs/moving-fplai.md](docs/moving-fplai.md) has the steps to move `fplai` over.

## Licence

[MIT](LICENSE). The colours are [Catppuccin](https://catppuccin.com), also MIT.
