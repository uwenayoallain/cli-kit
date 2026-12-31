# Extending cli-kit

There is no plugin system to learn. The look is data in `theme.json`, a shell
part is a function, and a Python part is anything Rich can print. The tests run
every example here.

## Change or add to the look

Edit `theme.json`, run `./generate`, and every language has it.

| Add | In `theme.json` | You get |
|---|---|---|
| A flavor | `flavors.dusk`, with the same colour names as the others | `CK_FLAVOR=dusk` |
| Another name for one | `aliases` | `CK_FLAVOR=<alias>` |
| A meaning for a colour | `roles`: `"deploy": "peach"` | `$CK_C_DEPLOY`, the Python style `deploy` |
| A mark | `marks`: `"deploy": "▲"` | `$CK_MARK_DEPLOY`, `MARKS["deploy"]` |
| Another spinner | `spinner`: a list of frames | both spinners |

A missing or misspelt colour is reported by name and nothing is written.

## A script's own parts

For one more kind of status line, `ui_status` takes a colour and a mark:

```bash
ui_deploy() { ui_status "$CK_C_ACCENT" ▲ "$@"; }
ui_deploy "Site is live"
```

For a new layout, use the toolkit the kit itself is built on. Each call leaves
its answer in `$CK_OUT` (`ck_wrap`: the array `CK_LINES`), so read it before the
next call.

| Call | Answer |
|---|---|
| `ck_cells <text>` | how many cells it takes on screen |
| `ck_pad <text> <width>` | padded with spaces |
| `ck_fit <text> <width>` | cut with `…` if it is longer |
| `ck_wrap <text> <width>` | the lines it wraps to |
| `ck_repeat <text> <count>` | repeated |

`ck_width` and `ck_fg "#rrggbb"` print theirs. The `CK_C_*` colours,
`CK_BOLD` and `CK_RESET` are empty when output is plain, so no part needs an
`if` for that.

```bash
# A name on the left, a state on the right, dots between.
ui_leader() {
    local name=$1 state=$2 gap
    ck_cells "$name$state"
    gap=$((40 - CK_OUT))
    ck_repeat . "$gap"
    printf '  %s %s%s%s %s\n' "$name" "$CK_C_RULE" "$CK_OUT" "$CK_RESET" "$state"
}
ui_leader "web" "up"
ui_leader "データベース" "down"
```

A script with its own brand sets `CK_ACCENT` before it sources `ui.sh`.

## An app's own parts in Python

```python
from rich.console import Group
from rich.text import Text

from cli_kit import MARKS, callout, definitions, make_console, surface

console = make_console(
    app=("Blog", "deploy"),
    accent="teal",                             # a palette name or "#rrggbb"
    styles={"deploy": "bold peach"},           # palette names follow CK_FLAVOR
    kinds={"deploy": ("▲", "deploy")},         # one more kind for callout
)
callout(console, "The site is live.", kind="deploy", title="Shipped")


def checklist(items):
    """A part is a function that returns something Rich can print."""
    return Group(*(
        Text.assemble((MARKS["ok"] if done else MARKS["dry"], "success" if done else "muted"),
                      "  ", name)
        for name, done in items
    ))


surface(console, [
    definitions([("Branch", "main")]),
    checklist([("Tests", True), ("Release notes", False)]),
], title="Before the next one")
```

`surface` takes any renderable, or a list of them. Two facts on the console help
a part that draws for itself: `console.bounded` is false in a pipe, where nothing
should be cut, and `console.animated` is true only where something can move.

## Another language

Add a function that writes the theme in `generate`, and list it in `WRITERS`.
Then `./generate path/to/theme.go` writes a copy into any repository and
`./generate --check` keeps it honest. The new tool should agree with every row of
`tests/settings.json` about when output is coloured.

## Before adding a part to the kit itself

Keep it in the tool until a second tool needs it. Then it wants: a line in the
README table, a place in the demo, and tests for a terminal, a pipe and a narrow
window.
