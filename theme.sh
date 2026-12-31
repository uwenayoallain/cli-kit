#!/usr/bin/env bash
# cli-kit theme: Catppuccin. Pick a flavor from theme.json with CK_FLAVOR, e.g.
# in ~/.bashrc; mocha is the default and matches the terminal profile.
#
# The colours and marks come from palette.sh, which ./generate writes from
# theme.json. This file adds the accent and the GUM_* environment variables,
# which gum reads as defaults for every command, so a bare `gum choose`
# anywhere on the machine is themed too.

_ck_here=${BASH_SOURCE[0]%/*}
[ "$_ck_here" != "${BASH_SOURCE[0]}" ] || _ck_here=.
# shellcheck source=palette.sh
. "$_ck_here/palette.sh"
unset _ck_here

# Accent used for headers, cursors, borders and selections: "#rrggbb", and
# anything else is ignored rather than printed as a broken escape.
if [[ ! "${CK_ACCENT:-}" =~ ^#[0-9a-fA-F]{6}$ ]]; then
    CK_ACCENT=$CK_ROLE_ACCENT
fi
CK_ROLE_ACCENT=$CK_ACCENT

# --- gum defaults ------------------------------------------------------------
export GUM_CHOOSE_CURSOR="❯ "
export GUM_CHOOSE_CURSOR_FOREGROUND="$CK_ACCENT"
export GUM_CHOOSE_HEADER_FOREGROUND="$CK_LAVENDER"
export GUM_CHOOSE_SELECTED_FOREGROUND="$CK_GREEN"
export GUM_CHOOSE_ITEM_FOREGROUND="$CK_TEXT"
export GUM_CHOOSE_SELECTED_PREFIX="◉ "
export GUM_CHOOSE_UNSELECTED_PREFIX="○ "
export GUM_CHOOSE_CURSOR_PREFIX="○ "

export GUM_FILTER_INDICATOR="❯"
export GUM_FILTER_INDICATOR_FOREGROUND="$CK_ACCENT"
export GUM_FILTER_MATCH_FOREGROUND="$CK_PEACH"
export GUM_FILTER_HEADER_FOREGROUND="$CK_LAVENDER"
export GUM_FILTER_PROMPT_FOREGROUND="$CK_ACCENT"
export GUM_FILTER_SELECTED_PREFIX="◉ "
export GUM_FILTER_UNSELECTED_PREFIX="○ "

export GUM_CONFIRM_PROMPT_FOREGROUND="$CK_LAVENDER"
export GUM_CONFIRM_SELECTED_BACKGROUND="$CK_ACCENT"
export GUM_CONFIRM_SELECTED_FOREGROUND="$CK_BASE"
export GUM_CONFIRM_UNSELECTED_BACKGROUND="$CK_SURFACE"
export GUM_CONFIRM_UNSELECTED_FOREGROUND="$CK_TEXT"

export GUM_INPUT_CURSOR_FOREGROUND="$CK_ACCENT"
export GUM_INPUT_PROMPT_FOREGROUND="$CK_ACCENT"
export GUM_INPUT_HEADER_FOREGROUND="$CK_LAVENDER"
export GUM_INPUT_PLACEHOLDER_FOREGROUND="$CK_OVERLAY"

export GUM_SPIN_SPINNER="dot"
export GUM_SPIN_SPINNER_FOREGROUND="$CK_ACCENT"
export GUM_SPIN_TITLE_FOREGROUND="$CK_TEXT"

export GUM_TABLE_BORDER="rounded"
export GUM_TABLE_BORDER_FOREGROUND="$CK_SURFACE"
export GUM_TABLE_HEADER_FOREGROUND="$CK_ACCENT"
export GUM_TABLE_SELECTED_FOREGROUND="$CK_GREEN"

export GUM_FORMAT_THEME="dracula"
