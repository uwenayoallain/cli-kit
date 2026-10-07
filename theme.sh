#!/usr/bin/env bash
# cli-kit theme: Catppuccin, Mocha (default, matches the terminal profile) or
# Frappe. Pick with CK_FLAVOR=mocha|frappe, e.g. in ~/.bashrc.
#
# One palette drives both halves of the kit:
#   * truecolor ANSI escapes for the zero-cost helpers (ui_ok, ui_info, ...)
#   * GUM_* environment variables, which gum reads as defaults for every
#     command, so a bare `gum choose` anywhere on the machine is themed too.
# Swap the hex values here to re-theme every script at once.

case "${CK_FLAVOR:-mocha}" in
    frappe|frapp*)
        CK_FLAVOR=frappe
        CK_ROSEWATER="#f2d5cf" CK_PINK="#f4b8e4"    CK_MAUVE="#ca9ee6"
        CK_RED="#e78284"       CK_PEACH="#ef9f76"   CK_YELLOW="#e5c890"
        CK_GREEN="#a6d189"     CK_TEAL="#81c8be"    CK_SKY="#99d1db"
        CK_BLUE="#8caaee"      CK_LAVENDER="#babbf1"
        CK_TEXT="#c6d0f5"      CK_SUBTEXT="#a5adce" CK_OVERLAY="#737994"
        CK_SURFACE="#51576d"   CK_BASE="#303446"
        ;;
    *)
        CK_FLAVOR=mocha
        CK_ROSEWATER="#f5e0dc" CK_PINK="#f5c2e7"    CK_MAUVE="#cba6f7"
        CK_RED="#f38ba8"       CK_PEACH="#fab387"   CK_YELLOW="#f9e2af"
        CK_GREEN="#a6e3a1"     CK_TEAL="#94e2d5"    CK_SKY="#89dceb"
        CK_BLUE="#89b4fa"      CK_LAVENDER="#b4befe"
        CK_TEXT="#cdd6f4"      CK_SUBTEXT="#a6adc8" CK_OVERLAY="#6c7086"
        CK_SURFACE="#45475a"   CK_BASE="#1e1e2e"
        ;;
esac

# Accent used for headers, cursors, borders and selections.
CK_ACCENT="${CK_ACCENT:-$CK_MAUVE}"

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
