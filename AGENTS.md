# cli-kit

The terminal look of my command-line tools: `ui.sh` for bash, `cli_kit` for
Python. Small on purpose: add a part only when one of my tools will use it.

## Careful

- `~/dotfiles` sources `ui.sh` straight from `~/projects/personal/cli-kit`, so
  whatever is checked out there is live on this machine, `install.sh` included.
  Work in a worktree and try it with `CK_DIR=$PWD pc-status`.
- Never run `pc-fix` or the dotfiles' `install.sh` as a test: they change the machine.
- The dotfiles use `ui_*`, `ck_has_gum`, `ck_interactive`, `CK_DIR`, `CK_STEPS`,
  `CK_C_*`, `CK_RESET` and `CK_BOLD`. `fplai` is written against the names
  `cli_kit` exports. Keep both working.

## Where things are

- `theme.json`: colours, roles, marks. Run `./generate` after editing it; never
  edit `palette.sh`, `src/cli_kit/_theme.py` or `theme.ts` by hand.
- `docs/extending.md`: how to add a flavor, a mark, a part or a language. The tests
  run its examples. `ck_*` in `ui.sh` is public; `_ck*` is not.
- `theme.sh`: the accent and gum's defaults. `ui.sh`: everything else in bash.
- `src/cli_kit/`: `_console.py` (settings, styles, width), `_output.py`,
  `_table.py`, `_progress.py`.
- `tests/settings.json`: when output is coloured, checked against both languages.

## Rules

- Printing never starts gum (about 40 to 80 ms a call); only prompts do. Helpers
  in `ui.sh` answer in `$CK_OUT` rather than through `$(...)`, for the same reason.
- `${#text}` is wrong for accents, Japanese and emoji. Use `ck_cells`.
- End no function on a bare `[ ... ] && ...`: it kills a `set -e` script.
- `import cli_kit` must not load `rich.progress` or pandas; a test checks.

## Commands

    uv run pytest                 # both languages, in real pseudo-terminals
    uv run docs/screenshots.py    # redraw the README pictures, then look at them
    ./demo                        # and: uv run python -m cli_kit
