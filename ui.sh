#!/usr/bin/env bash
# cli-kit: one look for every shell script on the machine.
#
#   . ~/projects/personal/cli-kit/ui.sh          (or wherever it is vendored)
#
# Everything that only prints is plain bash and starts no gum: gum costs about
# 80 ms a call, so it is kept for what bash cannot do well, the prompts and
# pickers.
#
# Everything degrades. With no terminal, NO_COLOR, CK_PLAIN=1 or TERM=dumb the
# same calls print plain text. Prompts use gum at a colour terminal, a typed
# answer at any other terminal, and their default when nobody is there, so
# scripts work in cron, CI and ssh. FORCE_COLOR=1 keeps colour in a pipe.
#
# Status       ui_info  ui_ok  ui_warn  ui_err  ui_dry  ui_note  ui_status
# Layout       ui_banner  ui_step  ui_kv  ui_rule  ui_meter  ui_summary
# Interaction  ui_confirm  ui_input  ui_choose  ui_pick
# Work         ui_spin  ui_table
# Your own     ck_cells  ck_pad  ck_fit  ck_wrap  ck_repeat  ck_fg  CK_C_*  CK_MARK_*
#
# Sourced, never executed. Needs bash 4.3. Defines functions and CK_* variables
# only; safe under `set -euo pipefail`. Names starting with _ck are internal.
#
# shellcheck disable=SC2153  # CK_C_* are assigned by name, from CK_ROLES

# Always the directory of this file, so a CK_DIR left in the environment can
# never mix two versions of the kit.
case "${BASH_SOURCE[0]}" in
    /*) CK_DIR=${BASH_SOURCE[0]%/*} ;;
    */*) CK_DIR=$PWD/${BASH_SOURCE[0]%/*} ;;
    *) CK_DIR=$PWD ;;
esac
# shellcheck source=theme.sh
. "$CK_DIR/theme.sh"

# --- Capabilities ------------------------------------------------------------

ck_has_gum() { command -v gum > /dev/null 2>&1; }

# Read once, here: later calls often run inside $(...), where stdout is a pipe.
CK_TTY=0
[ -t 1 ] && CK_TTY=1
CK_COLOR=$CK_TTY
[ -n "${FORCE_COLOR:-}" ] && [ "${FORCE_COLOR:-}" != 0 ] && CK_COLOR=1
if [ -n "${NO_COLOR:-}" ] || [ -n "${CK_PLAIN:-}" ] || [ "${TERM:-}" = dumb ]; then
    CK_COLOR=0
fi

# Interactive widgets need gum and a terminal on both ends.
ck_interactive() {
    [ "$CK_COLOR" = 1 ] && [ "$CK_TTY" = 1 ] && [ -t 0 ] && ck_has_gum
}

# Somebody is there to type an answer, with or without gum.
_ck_can_ask() { [ "$CK_TTY" = 1 ] && [ -t 0 ]; }

# "#rrggbb" -> 24-bit foreground escape.
ck_fg() {
    [ "$CK_COLOR" = 1 ] || return 0
    printf '\033[38;2;%d;%d;%dm' "0x${1:1:2}" "0x${1:3:2}" "0x${1:5:2}"
}

# The same into a variable: a subshell per colour was most of the cost of sourcing.
_ck_set_fg() {
    if [ "$CK_COLOR" = 1 ]; then
        printf -v "$1" '\033[38;2;%d;%d;%dm' "0x${2:1:2}" "0x${2:3:2}" "0x${2:5:2}"
    else
        printf -v "$1" '%s' ''
    fi
}
CK_RESET='' CK_BOLD=''
[ "$CK_COLOR" = 0 ] || CK_RESET=$'\033[0m' CK_BOLD=$'\033[1m'

# One CK_C_<ROLE> escape for every role in theme.json, empty without colour.
for _ck_role in "${CK_ROLES[@]}"; do
    _ck_hex=CK_ROLE_$_ck_role
    _ck_set_fg "CK_C_$_ck_role" "${!_ck_hex}"
done
unset _ck_role _ck_hex

# --- Measuring text ----------------------------------------------------------
# The toolkit every part below is made of, and what a script's own parts should
# use. These answer in $CK_OUT (or $CK_LINES) instead of printing, because a
# $(...) per word is what makes shell layout code slow. Read the answer before
# the next call. docs/extending.md has examples.

# Cells a string takes on screen: 日 is two, a combining accent is none, and
# colour escapes are none. ${#text} is only right for plain ASCII.
ck_cells() {
    # Decode UTF-8 whatever the caller's locale is; cron often runs in C.
    local LC_ALL=C.UTF-8 2>/dev/null
    local text=$1 char code i
    while [[ $text == *$'\033['*m* ]]; do
        char=${text#*$'\033['}
        text=${text%%$'\033['*}${char#*m}
    done
    CK_OUT=${#text}
    [[ $text == *[!\ -~]* ]] || return 0
    CK_OUT=0
    for ((i = 0; i < ${#text}; i++)); do
        char=${text:i:1}
        printf -v code '%d' "'$char"
        if ((code < 0x300)); then
            CK_OUT=$((CK_OUT + 1))
        elif ((code <= 0x36f || (code >= 0x200b && code <= 0x200f) ||
            (code >= 0x20d0 && code <= 0x20ff) || (code >= 0xfe00 && code <= 0xfe0f))); then
            :
        elif ((code >= 0x1100 && code <= 0x115f || code >= 0x2e80 && code <= 0xa4cf && code != 0x303f ||
            code >= 0xac00 && code <= 0xd7a3 || code >= 0xf900 && code <= 0xfaff ||
            code >= 0xfe30 && code <= 0xfe6f || code >= 0xff00 && code <= 0xff60 ||
            code >= 0xffe0 && code <= 0xffe6 || code >= 0x1f300 && code <= 0x1f64f ||
            code >= 0x1f680 && code <= 0x1f6ff || code >= 0x1f900 && code <= 0x1f9ff ||
            code >= 0x20000 && code <= 0x3fffd)) || [[ $char == [⌚⌛⏩⏪⏫⏬⏰⏳⚡⛔✅✋✨❌❎❓❔❕❗➕➖➗⬛⬜⭐⭕] ]]; then
            CK_OUT=$((CK_OUT + 2))
        else
            CK_OUT=$((CK_OUT + 1))
        fi
    done
}

# ck_pad <text> <width>: the text plus the spaces that fill the width.
ck_pad() {
    ck_cells "$1"
    local gap=$(($2 - CK_OUT))
    [ "$gap" -gt 0 ] || gap=0
    printf -v CK_OUT '%s%*s' "$1" "$gap" ''
}

# ck_fit <text> <width>: cut to the width, ending in … when cut.
ck_fit() {
    ck_cells "$1"
    if [ "$CK_OUT" -le "$2" ]; then
        CK_OUT=$1
        return
    fi
    local LC_ALL=C.UTF-8 2>/dev/null
    local out='' used=0 i
    for ((i = 0; i < ${#1}; i++)); do
        ck_cells "${1:i:1}"
        used=$((used + CK_OUT))
        [ "$used" -lt "$2" ] || break
        out+=${1:i:1}
    done
    CK_OUT=$out…
}

# ck_wrap <text> <width>: fills CK_LINES, breaking at spaces. A word longer
# than the width (a path, a sentence of Japanese) is split where it has to be.
ck_wrap() {
    local LC_ALL=C.UTF-8 2>/dev/null
    local width=$2 text line used word cells i
    local -a words
    CK_LINES=()
    while IFS= read -r text; do
        ck_cells "$text"
        if [ "$CK_OUT" -le "$width" ]; then
            CK_LINES+=("$text")
            continue
        fi
        line='' used=0
        IFS=$' \t' read -ra words <<< "$text"
        for word in "${words[@]}"; do
            ck_cells "$word"
            cells=$CK_OUT
            if [ "$used" -gt 0 ] && [ $((used + 1 + cells)) -le "$width" ]; then
                line+=" $word" used=$((used + 1 + cells))
                continue
            fi
            [ "$used" -eq 0 ] || CK_LINES+=("$line")
            line=$word used=$cells
            [ "$cells" -gt "$width" ] || continue
            line='' used=0
            for ((i = 0; i < ${#word}; i++)); do
                ck_cells "${word:i:1}"
                if [ $((used + CK_OUT)) -gt "$width" ]; then
                    CK_LINES+=("$line")
                    line='' used=0
                fi
                line+=${word:i:1} used=$((used + CK_OUT))
            done
        done
        [ "$used" -eq 0 ] || CK_LINES+=("$line")
    done <<< "$1"
}

# ck_repeat <char> <count>
ck_repeat() {
    CK_OUT=''
    [ "$2" -gt 0 ] || return 0
    printf -v CK_OUT '%*s' "$2" ''
    CK_OUT=${CK_OUT// /$1}
}

# The window's real width, asked again each time so a resize is noticed.
_ck_cols() {
    local size=''
    if [ "$CK_TTY" = 1 ]; then
        size=$(stty size < /dev/tty 2>/dev/null) || size=''
        size=${size##* }
    fi
    CK_OUT=${size:-${COLUMNS:-80}}
    [[ $CK_OUT =~ ^[0-9]+$ ]] && [ "$CK_OUT" -gt 0 ] || CK_OUT=80
    [ "$CK_OUT" -ge 20 ] || CK_OUT=20
}

# The width layout uses: the window, but never wider than 80.
_ck_layout_cols() {
    _ck_cols
    [ "$CK_OUT" -le 80 ] || CK_OUT=80
}
ck_width() {
    _ck_layout_cols
    echo "$CK_OUT"
}

# --- Status lines (no subprocess) -------------------------------------------

CK_WARNINGS=()
CK_STEP=0
CK_STEPS="${CK_STEPS:-0}"

# Lines after the first hang under the text, not under the mark.
_ck_hang() { CK_OUT=${1//$'\n'/$'\n'    }; }

# ui_status <colour> <mark> <text>...: the line the others are made of, for a
# script's own kinds: ui_status "$CK_C_ACCENT" ▲ "Deployed".
ui_status() {
    _ck_hang "${*:3}"
    printf '  %s%s%s %s\n' "$1" "$2" "$CK_RESET" "$CK_OUT"
}
ui_info() { ui_status "$CK_C_INFO" "$CK_MARK_INFO" "$@"; }
ui_ok()   { ui_status "$CK_C_OK" "$CK_MARK_OK" "$@"; }
ui_dry()  { _ck_hang "$*"; printf '  %s%s %s%s\n' "$CK_C_MUTED" "$CK_MARK_DRY" "$CK_OUT" "$CK_RESET"; }
ui_note() { printf '  %s%s%s\n' "$CK_C_MUTED" "${*//$'\n'/$'\n'  }" "$CK_RESET"; }
ui_err() {
    local color=$CK_C_ERR reset=$CK_RESET
    # `script 2> errors.log` from a terminal must not fill the log with escapes.
    [ -t 2 ] || [ "$CK_TTY" = 0 ] || color='' reset=''
    _ck_hang "$*"
    printf '  %s%s %s%s\n' "$color" "$CK_MARK_ERR" "$CK_OUT" "$reset" >&2
}
# Warnings are printed now and repeated by ui_summary, so one line that needs
# attention cannot scroll away during a long run.
ui_warn() {
    ui_status "$CK_C_WARN" "$CK_MARK_WARN" "$@"
    CK_WARNINGS+=("$*")
}

# --- Layout -----------------------------------------------------------------

# ui_rule [char]: a full-width line.
ui_rule() {
    _ck_layout_cols
    ck_repeat "${1:-─}" "$CK_OUT"
    printf '%s%s%s\n' "$CK_C_RULE" "$CK_OUT" "$CK_RESET"
}

# ui_step <title>: section header, numbered "n/N" when CK_STEPS is set.
ui_step() {
    CK_STEP=$((CK_STEP + 1))
    local counter='' title="$*" pad
    [ "${CK_STEPS:-0}" -gt 0 ] && counter="$CK_STEP/$CK_STEPS  "
    _ck_layout_cols
    pad=$((CK_OUT - ${#counter} - 5))
    ck_cells "$title"
    pad=$((pad - CK_OUT))
    ck_repeat ─ "$pad"
    printf '\n%s%s%s%s %s%s%s%s%s%s%s%s%s\n' \
        "$CK_BOLD" "$CK_C_ACCENT" "$CK_MARK_STEP" "$CK_RESET" \
        "$CK_C_MUTED" "$counter" "$CK_RESET" \
        "$CK_BOLD" "$title" "$CK_RESET" "$CK_C_RULE" "${CK_OUT:+ $CK_OUT}" "$CK_RESET"
}

# _ck_key_width <key> <value>...: the widest key, at least 10.
_ck_key_width() {
    local width=10
    while [ $# -ge 2 ]; do
        ck_cells "$1"
        [ "$CK_OUT" -le "$width" ] || width=$CK_OUT
        shift 2
    done
    CK_OUT=$width
}

# ui_kv <key> <value>...: aligned key/value lines.
ui_kv() {
    _ck_key_width "$@"
    local width=$CK_OUT
    while [ $# -ge 2 ]; do
        ck_pad "$1" "$width"
        printf '  %s%s%s %s\n' "$CK_C_MUTED" "$CK_OUT" "$CK_RESET" "$2"
        shift 2
    done
}

# ui_meter <percent> [width]: a bar for the end of a line, with no newline:
#   ui_kv Memory "$(ui_meter 60)  60%"
# Yellow from 75 and red from 90. Heavy and light strokes keep it readable
# without colour.
ui_meter() {
    local percent=$1 width=${2:-24} color=$CK_C_OK full
    [ "$percent" -le 100 ] || percent=100
    [ "$percent" -ge 0 ] || percent=0
    if [ "$percent" -ge 90 ]; then color=$CK_C_ERR; elif [ "$percent" -ge 75 ]; then color=$CK_C_WARN; fi
    full=$((percent * width / 100))
    ck_repeat ━ "$full"
    printf '%s%s' "$color" "$CK_OUT"
    ck_repeat ─ $((width - full))
    printf '%s%s%s' "$CK_C_RULE" "$CK_OUT" "$CK_RESET"
}

# ui_banner <title> <subtitle> [<key> <value>]...
# A rounded box: title, subtitle, then aligned key/value rows. Long values wrap
# under themselves. Printed in one write, so a redraw loop does not flicker.
ui_banner() {
    local title=$1 subtitle=${2:-} key_width inner edge box='' line key
    shift
    [ $# -eq 0 ] || shift
    _ck_key_width "$@"
    key_width=$CK_OUT

    if [ "$CK_COLOR" != 1 ]; then
        printf '\n== %s ==\n' "$title"
        [ -z "$subtitle" ] || printf '   %s\n' "$subtitle"
        while [ $# -ge 2 ]; do
            ck_pad "$1" "$key_width"
            printf '   %s %s\n' "$CK_OUT" "$2"
            shift 2
        done
        return 0
    fi

    _ck_layout_cols
    inner=$((CK_OUT - 8))
    edge="$CK_C_ACCENT│$CK_RESET"
    ck_repeat ─ $((inner + 4))
    local rule=$CK_OUT

    ck_wrap "$title" "$inner"
    for line in "${CK_LINES[@]}"; do
        ck_pad "$line" "$inner"
        box+="$edge  $CK_BOLD$CK_C_ACCENT$CK_OUT$CK_RESET  $edge"$'\n'
    done
    if [ -n "$subtitle" ]; then
        ck_wrap "$subtitle" "$inner"
        for line in "${CK_LINES[@]}"; do
            ck_pad "$line" "$inner"
            box+="$edge  $CK_C_TEXT$CK_OUT$CK_RESET  $edge"$'\n'
        done
    fi
    # Keys never take more than half of a narrow box.
    [ "$key_width" -le $((inner / 2)) ] || key_width=$((inner / 2))
    while [ $# -ge 2 ]; do
        ck_fit "$1" "$key_width"
        key=$CK_OUT
        ck_wrap "$2" $((inner - key_width - 1))
        for line in "${CK_LINES[@]}"; do
            ck_pad "$key" "$key_width"
            box+="$edge  $CK_C_MUTED$CK_OUT$CK_RESET "
            ck_pad "$line" $((inner - key_width - 1))
            box+="$CK_OUT$CK_RESET  $edge"$'\n'
            key=''
        done
        shift 2
    done
    printf '\n%s\n%s%s\n' "$CK_C_ACCENT╭$rule╮$CK_RESET" "$box" "$CK_C_ACCENT╰$rule╯$CK_RESET"
}

# ui_summary <start-epoch>: elapsed time plus every ui_warn of the run.
ui_summary() {
    local now took warning
    printf -v now '%(%s)T' -1
    took="$(((now - $1) / 60))m $(((now - $1) % 60))s"
    if [ ${#CK_WARNINGS[@]} -eq 0 ]; then
        printf '\n%s%s%s Done in %s, no warnings.%s\n' "$CK_BOLD" "$CK_C_OK" "$CK_MARK_OK" "$took" "$CK_RESET"
        return 0
    fi
    printf '\n%s%s%s Done in %s with %d warning(s):%s\n' \
        "$CK_BOLD" "$CK_C_WARN" "$CK_MARK_WARN" "$took" "${#CK_WARNINGS[@]}" "$CK_RESET"
    for warning in "${CK_WARNINGS[@]}"; do
        _ck_hang "$warning"
        printf '  %s%s%s %s\n' "$CK_C_WARN" "$CK_MARK_BULLET" "$CK_RESET" "$CK_OUT"
    done
}

# --- Interaction ------------------------------------------------------------
# Questions go to stderr, because the answer is what these print on stdout.

# ui_confirm <question> [yes|no]: returns 0 for yes. Nobody there -> default.
ui_confirm() {
    local q=$1 def=${2:-yes} hint='[Y/n]' ans=''
    if ck_interactive; then
        if [ "$def" = no ]; then gum confirm --default=false -- "$q"; else gum confirm --default=true -- "$q"; fi
        return
    fi
    if _ck_can_ask; then
        [ "$def" = no ] && hint='[y/N]'
        read -r -p "  $q $hint " ans || echo >&2
    fi
    [[ ${ans:-$def} == [Yy]* ]]
}

# ui_input <prompt> [default] [placeholder]: prints the answer.
ui_input() {
    local prompt=$1 def=${2:-} placeholder=${3:-} ans=''
    if ck_interactive; then
        gum input --header="$prompt" --value="$def" --placeholder="$placeholder"
        return
    fi
    if _ck_can_ask; then
        read -r -p "  $prompt${def:+ [$def]} " ans || echo >&2
    fi
    printf '%s\n' "${ans:-$def}"
}

# _ck_ask_numbers <hint>: the typed numbers in CK_OUT; 1 on "q" or end of input.
_ck_ask_numbers() {
    CK_OUT=''
    read -r -p "  $1 " CK_OUT || { echo >&2; return 1; }
    [[ $CK_OUT != [Qq]* ]]
}

# ui_choose <header> <option>...: one option, printed. Returns 1 if cancelled.
# Nobody there -> the first option.
ui_choose() {
    local header=$1 i
    shift
    [ $# -gt 0 ] || return 1
    if ck_interactive; then
        gum choose --header="$header" -- "$@"
        return
    fi
    if _ck_can_ask; then
        printf '\n  %s\n' "$header" >&2
        for ((i = 1; i <= $#; i++)); do printf '  %2d) %s\n' "$i" "${!i}" >&2; done
        while true; do
            _ck_ask_numbers "Number, or q to cancel [1]:" || return 1
            i=${CK_OUT:-1}
            [[ $i =~ ^[0-9]{1,4}$ ]] && ((10#$i >= 1 && 10#$i <= $#)) && break
            echo "  Type a number from 1 to $#." >&2
        done
        i=$((10#$i))
        printf '%s\n' "${!i}"
        return
    fi
    printf '%s\n' "$1"
}

# ui_pick <header> <result-array> <tag> <label> <on|off> ...
# Multi-select. Stores the chosen tags in <result-array>; returns 1 if the
# user cancelled (Esc / Ctrl-C). Items start ticked when <on>. With nobody
# there, the <on> items are the answer, so scripts stay unattended-safe.
# (Internals are _ck_-prefixed so no caller's result-array name can collide.)
ui_pick() {
    local _ck_header=$1
    local -n _ck_out=$2
    shift 2
    local -a _ck_tags=() _ck_labels=() _ck_states=()
    while [ $# -ge 3 ]; do
        _ck_tags+=("$1") _ck_labels+=("$2") _ck_states+=("$3")
        shift 3
    done
    _ck_out=()
    [ ${#_ck_tags[@]} -gt 0 ] || return 0

    # "tag  label" lines, aligned.
    local _ck_i _ck_width=0
    local -a _ck_rows=()
    for _ck_i in "${!_ck_tags[@]}"; do
        ck_cells "${_ck_tags[$_ck_i]}"
        [ "$CK_OUT" -le "$_ck_width" ] || _ck_width=$CK_OUT
    done
    for _ck_i in "${!_ck_tags[@]}"; do
        if [ -n "${_ck_labels[$_ck_i]}" ]; then
            ck_pad "${_ck_tags[$_ck_i]}" "$_ck_width"
            _ck_rows+=("$CK_OUT  ${_ck_labels[$_ck_i]}")
        else
            _ck_rows+=("${_ck_tags[$_ck_i]}")
        fi
    done

    if ck_interactive; then
        local _ck_ticked='' _ck_row _ck_picked
        for _ck_i in "${!_ck_rows[@]}"; do
            [ "${_ck_states[$_ck_i]}" = on ] || continue
            # gum splits --selected at commas, so a comma in a label is escaped.
            _ck_row=${_ck_rows[$_ck_i]//\\/\\\\}
            _ck_ticked+="${_ck_ticked:+,}${_ck_row//,/\\,}"
        done
        _ck_picked=$(gum choose --no-limit --height 20 \
            --header="$_ck_header" --selected="$_ck_ticked" -- "${_ck_rows[@]}") || return 1
        while IFS= read -r _ck_row; do
            [ -n "$_ck_row" ] || continue
            for _ck_i in "${!_ck_rows[@]}"; do
                [ "${_ck_rows[$_ck_i]}" != "$_ck_row" ] || _ck_out+=("${_ck_tags[$_ck_i]}")
            done
        done <<< "$_ck_picked"
        return 0
    fi

    if _ck_can_ask; then
        local _ck_box _ck_number
        while true; do
            printf '\n  %s\n' "$_ck_header" >&2
            for _ck_i in "${!_ck_rows[@]}"; do
                _ck_box='[ ]'
                [ "${_ck_states[$_ck_i]}" != on ] || _ck_box='[x]'
                printf '  %2d) %s %s\n' $((_ck_i + 1)) "$_ck_box" "${_ck_rows[$_ck_i]}" >&2
            done
            _ck_ask_numbers "Numbers to switch, Enter to accept, q to cancel:" || return 1
            [ -n "$CK_OUT" ] || break
            for _ck_number in ${CK_OUT//[!0-9]/ }; do
                _ck_i=$((10#$_ck_number - 1))
                [ "$_ck_i" -ge 0 ] && [ "$_ck_i" -lt ${#_ck_tags[@]} ] || continue
                if [ "${_ck_states[$_ck_i]}" = on ]; then _ck_states[_ck_i]=off; else _ck_states[_ck_i]=on; fi
            done
        done
    fi
    for _ck_i in "${!_ck_tags[@]}"; do
        [ "${_ck_states[$_ck_i]}" != on ] || _ck_out+=("${_ck_tags[$_ck_i]}")
    done
    return 0
}

# --- Work -------------------------------------------------------------------

# _ck_spinner <title> <parent-pid> <log>: redraws one line until it is killed,
# or, if the parent was killed outright, until it notices and tidies up.
_ck_spinner() {
    local parent=$2 log=$3 i=0 start now took title
    _ck_cols
    ck_fit "$1" $((CK_OUT - 14))
    title=$CK_OUT
    printf -v start '%(%s)T' -1
    printf '\033[?25l'
    while kill -0 "$parent" 2>/dev/null; do
        printf -v now '%(%s)T' -1
        took=''
        [ "$now" -le "$start" ] || took=" $CK_C_MUTED$((now - start))s"
        printf '\r\033[K  %s%s%s %s%s%s' "$CK_C_ACCENT" \
            "${CK_SPINNER[i++ % ${#CK_SPINNER[@]}]}" "$CK_RESET" "$title" "$took" "$CK_RESET"
        sleep 0.1
    done
    printf '\r\033[K\033[?25h'
    rm -f "$log"
}

# ui_spin <title> <command> [args...]
# Runs the command (a program or a function of the script) behind a spinner and
# prints a ✓/✗ line with the elapsed time. Output is captured; on failure the
# end of it is replayed so nothing is lost. The command gets its own subshell:
# variables it sets do not come back.
ui_spin() {
    # $BASHPID is read here: in the `&` line it would be the spinner's own.
    local title=$1 log rc=0 start now spinner='' self=$BASHPID
    local interrupted='' old_trap=''
    shift
    log=$(mktemp)
    printf -v start '%(%s)T' -1
    if [ "$CK_COLOR" = 1 ] && [ -t 1 ]; then
        # Ctrl-C must not leave a spinner running or the cursor hidden, so it is
        # held until the line is clean and then passed on to the script.
        old_trap=$(trap -p INT)
        trap 'interrupted=1' INT
        _ck_spinner "$title" "$self" "$log" &
        spinner=$!
    else
        ui_info "$title"
    fi
    ("$@") > "$log" 2>&1 || rc=$?
    if [ -n "$spinner" ]; then
        kill "$spinner" 2>/dev/null || true
        wait "$spinner" 2>/dev/null || true
        printf '\r\033[K\033[?25h'
        trap - INT
        [ -z "$old_trap" ] || eval "$old_trap"
        if [ -n "$interrupted" ]; then
            rm -f "$log"
            kill -INT "$self"
            return 130
        fi
    fi
    printf -v now '%(%s)T' -1
    if [ "$rc" -eq 0 ]; then
        printf '  %s%s%s %s %s(%ss)%s\n' "$CK_C_OK" "$CK_MARK_OK" "$CK_RESET" \
            "$title" "$CK_C_MUTED" $((now - start)) "$CK_RESET"
    else
        printf '  %s%s%s %s %s(exit %d)%s\n' "$CK_C_ERR" "$CK_MARK_ERR" "$CK_RESET" \
            "$title" "$CK_C_MUTED" "$rc" "$CK_RESET"
        tail -n 30 "$log" | sed 's/^/      /' >&2
    fi
    rm -f "$log"
    return "$rc"
}

# _ck_csv <line>: fills _ck_fields, honouring "quoted, fields" and "" inside.
_ck_csv() {
    local rest=$1 field
    _ck_fields=()
    while true; do
        field=''
        if [[ $rest == '"'* ]]; then
            rest=${rest#\"}
            while [[ $rest == *'"'* ]]; do
                field+=${rest%%\"*}
                rest=${rest#*\"}
                [[ $rest == '"'* ]] || break
                field+='"'
                rest=${rest#\"}
            done
        fi
        field+=${rest%%,*}
        _ck_fields+=("$field")
        [[ $rest == *,* ]] || break
        rest=${rest#*,}
    done
}

# ui_table < csv: first row is the header. A rounded table that shrinks its
# widest columns to the window, or plain aligned columns that are never cut.
ui_table() {
    local line rows=0 cols=0 r c total widest out='' cell color
    local -a widths=()
    local -A cells=()
    while IFS= read -r line || [ -n "$line" ]; do
        line=${line%$'\r'}
        [ -n "$line" ] || continue
        _ck_csv "$line"
        [ ${#_ck_fields[@]} -le "$cols" ] || cols=${#_ck_fields[@]}
        for c in "${!_ck_fields[@]}"; do
            cells[$rows,$c]=${_ck_fields[$c]}
            ck_cells "${_ck_fields[$c]}"
            [ "$CK_OUT" -le "${widths[$c]:-0}" ] || widths[c]=$CK_OUT
        done
        rows=$((rows + 1))
    done
    [ "$rows" -gt 0 ] || return 0

    if [ "$CK_COLOR" != 1 ]; then
        for ((r = 0; r < rows; r++)); do
            line=''
            for ((c = 0; c < cols; c++)); do
                ck_pad "${cells[$r,$c]:-}" $((${widths[$c]:-0} + 2))
                line+=$CK_OUT
            done
            printf '%s\n' "${line%"${line##*[! ]}"}"
        done
        return 0
    fi

    total=$((3 * cols + 1))
    for ((c = 0; c < cols; c++)); do
        widths[c]=${widths[$c]:-0}
        total=$((total + widths[c]))
    done
    _ck_cols
    while [ "$total" -gt "$CK_OUT" ]; do
        widest=0
        for ((c = 1; c < cols; c++)); do
            [ "${widths[$c]}" -le "${widths[$widest]}" ] || widest=$c
        done
        [ "${widths[$widest]}" -gt 3 ] || break
        widths[widest]=$((widths[widest] - 1)) total=$((total - 1))
    done

    local top='╭' middle='├' bottom='╰'
    for ((c = 0; c < cols; c++)); do
        ck_repeat ─ $((widths[c] + 2))
        top+=$CK_OUT middle+=$CK_OUT bottom+=$CK_OUT
        if [ $((c + 1)) -lt "$cols" ]; then top+='┬' middle+='┼' bottom+='┴'; fi
    done
    _ck_set_fg color "$CK_SURFACE"
    out="$color$top╮$CK_RESET"$'\n'
    for ((r = 0; r < rows; r++)); do
        for ((c = 0; c < cols; c++)); do
            ck_fit "${cells[$r,$c]:-}" "${widths[$c]}"
            ck_pad "$CK_OUT" "${widths[$c]}"
            cell=$CK_OUT
            [ "$r" -gt 0 ] || cell="$CK_BOLD$CK_C_TITLE$cell"
            out+="$color│$CK_RESET $cell$CK_RESET "
        done
        out+="$color│$CK_RESET"$'\n'
        [ "$r" -gt 0 ] || out+="$color$middle┤$CK_RESET"$'\n'
    done
    printf '%s%s\n' "$out" "$color$bottom╯$CK_RESET"
}
