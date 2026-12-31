# Moving fplai to cli-kit

Tried on a copy of `fplai`: its own terminal tests pass, the 80 and 60 column
screens match, and start-up time is the same. Only `terminal.py` changes;
`cli.py` keeps its imports.

1. **Add the package.** The Docker image and the GitHub workflow run
   `uv sync --frozen` with no key for this private repository, so use a wheel:

       cd ~/projects/personal/cli-kit && uv build --wheel -o ~/projects/personal/fpl/vendor
       cd ~/projects/personal/fpl && uv add ./vendor/cli_kit-0.1.0-py3-none-any.whl

   In the `Dockerfile`, add `COPY vendor ./vendor` before the first `uv sync`.

2. **Replace `src/fplai/terminal.py`** with the brand and nothing else:

       """fplai's look: cli-kit's parts in this app's colours."""
       import cli_kit
       from cli_kit import (  # noqa: F401  re-exported for cli.py
           add_column, callout, dataframe_table, definitions, header, new_table,
           notes, progress_callback, report, run_stages, section_row, surface,
           workflow_progress, working,
       )

       STYLES = {
           "brand": "bold #00ff87", "brand.alt": "bold #04f5ff",
           "accent": "bold #e90052", "heading": "bold #ffffff",
           "muted": "#9295a5", "success": "bold #00ff87",
           "warning": "bold #ffd166", "error": "bold #ff5c7a",
           "info": "bold #04f5ff", "value": "bold #04f5ff",
           "rule": "#4b4468", "stripe": "on #171020",
       }


       def make_console(**kwargs) -> cli_kit.KitConsole:
           return cli_kit.make_console(app=("FPL", "AI"), styles=STYLES, **kwargs)

3. **Run** `uv run pytest tests/test_terminal.py tests/test_preferences.py`, then
   look at `uv run fplai targets` at 80 columns and through a pipe.

What changes on screen: the info and error marks become `→` and `✗`, a value a table
lacks shows as `-` instead of a long dash, tables open
with one blank line instead of two, a table too wide for the window hides whole
columns and names them, and a pipe gets every column in full.

Keep building the console in `cli.py`, as now, and not in a module that
`warm.py` preloads: colour is decided once, when the console is made.
