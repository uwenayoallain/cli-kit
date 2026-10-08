#!/usr/bin/env bash
# cli-kit: one look for every shell script on the machine.
#
#   . ~/cli-kit/ui.sh          (or wherever it is vendored)
#
# Built on gum (github.com/charmbracelet/gum) for anything interactive or
# boxed, and on plain truecolor ANSI for log lines. gum costs ~40 ms per call,
# so it is only used where it earns that: prompts, pickers, spinners, boxes,
# tables. Status lines (ui_ok, ui_info, ...) never spawn a process.
#
# Everything degrades: with no terminal, NO_COLOR, CK_PLAIN=1, or no gum
# installed, the same calls print plain text and prompts take their defaults
# (or fall back to whiptail / read), so scripts work in cron, CI and ssh.
#
# Status       ui_info  ui_ok  ui_warn  ui_err  ui_dry  ui_note
# Layout       ui_banner  ui_step  ui_kv  ui_rule  ui_summary
# Interaction  ui_confirm  ui_input  ui_choose  ui_pick  ui_filter
# Work         ui_spin  ui_table
#
# Sourced, never executed. Defines functions only; safe under `set -euo pipefail`.

CK_DIR="${CK_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"
# shellcheck source=theme.sh
. "$CK_DIR/theme.sh"

# --- Capabilities ------------------------------------------------------------

ck_has_gum() { command -v gum > /dev/null 2>&1; }

# Colors: a terminal on stdout, and NO_COLOR / CK_PLAIN unset.
if [ -t 1 ] && [ -z "${NO_COLOR:-}" ] && [ -z "${CK_PLAIN:-}" ]; then
    CK_COLOR=1
else
    CK_COLOR=0
fi

# Interactive widgets need gum and a terminal on both ends.
ck_interactive() {
    [ "$CK_COLOR" = 1 ] && [ -t 0 ] && ck_has_gum
}

# "#rrggbb" -> 24-bit foreground escape.
ck_fg() {
    [ "$CK_COLOR" = 1 ] || return 0
    local h=${1#\#}
    printf '\033[38;2;%d;%d;%dm' "0x${h:0:2}" "0x${h:2:2}" "0x${h:4:2}"
}

if [ "$CK_COLOR" = 1 ]; then
    CK_RESET=$'\033[0m' CK_BOLD=$'\033[1m' CK_DIM=$'\033[2m'
else
    CK_RESET='' CK_BOLD='' CK_DIM=''
fi
CK_C_ACCENT=$(ck_fg "$CK_ACCENT")
CK_C_OK=$(ck_fg "$CK_GREEN")
CK_C_INFO=$(ck_fg "$CK_BLUE")
CK_C_WARN=$(ck_fg "$CK_YELLOW")
CK_C_ERR=$(ck_fg "$CK_RED")
CK_C_MUTED=$(ck_fg "$CK_OVERLAY")
CK_C_TEXT=$(ck_fg "$CK_TEXT")

# --- Status lines (no subprocess) -------------------------------------------

CK_WARNINGS=()
CK_STEP=0
CK_STEPS="${CK_STEPS:-0}"

ui_info() { printf '  %s→%s %s\n' "$CK_C_INFO" "$CK_RESET" "$*"; }
ui_ok()   { printf '  %s✓%s %s\n' "$CK_C_OK" "$CK_RESET" "$*"; }
ui_note() { printf '  %s%s%s\n' "$CK_C_MUTED" "$*" "$CK_RESET"; }
ui_dry()  { printf '  %s◌ %s%s\n' "$CK_C_MUTED" "$*" "$CK_RESET"; }
ui_err()  { printf '  %s✗ %s%s\n' "$CK_C_ERR" "$*" "$CK_RESET" >&2; }
# Warnings are printed now and repeated by ui_summary, so one line that needs
# attention cannot scroll away during a long run.
ui_warn() {
    printf '  %s!%s %s\n' "$CK_C_WARN" "$CK_RESET" "$*"
    CK_WARNINGS+=("$*")
}

# --- Layout -----------------------------------------------------------------

ck_width() {
    local cols
    cols=$(tput cols 2>/dev/null || echo 80)
    [ "$cols" -gt 80 ] && cols=80
    echo "$cols"
}

# ui_rule [char]: a full-width line in the muted color.
ui_rule() {
    local w line="" ch=${1:-─}
    w=$(ck_width)
    while [ ${#line} -lt "$w" ]; do line+=$ch; done
    printf '%s%s%s\n' "$CK_C_MUTED" "$line" "$CK_RESET"
}

# ui_step <title>: section header, numbered "[n/N]" when CK_STEPS is set.
ui_step() {
    CK_STEP=$((CK_STEP + 1))
    local counter="" title rule="" pad
    [ "$CK_STEPS" -gt 0 ] && counter="$CK_STEP/$CK_STEPS  "
    title="$*"
    pad=$(( $(ck_width) - ${#counter} - ${#title} - 5 ))
    while [ "$pad" -gt 0 ]; do rule+="─"; pad=$((pad - 1)); done
    printf '\n%s%s●%s %s%s%s%s%s %s%s%s\n' \
        "$CK_BOLD" "$CK_C_ACCENT" "$CK_RESET" \
        "$CK_C_MUTED" "$counter" "$CK_RESET" \
        "$CK_BOLD" "$title" "$CK_C_MUTED" "$rule" "$CK_RESET"
}

# ui_kv <key> <value>...: aligned key/value lines.
ui_kv() {
    while [ $# -ge 2 ]; do
        printf '  %s%-10s%s %s\n' "$CK_C_MUTED" "$1" "$CK_RESET" "$2"
        shift 2
    done
}

# ui_banner <title> <subtitle> [<key> <value>]...
# A rounded box: title, subtitle, then aligned key/value rows.
ui_banner() {
    local title=$1 subtitle=$2
    shift 2
    local rows=() inner
    inner=$(( $(ck_width) - 6 ))
    while [ $# -ge 2 ]; do
        rows+=("$(printf '%-10s %s' "$1" "$2")")
        shift 2
    done
    if ck_has_gum && [ "$CK_COLOR" = 1 ]; then
        local head body=""
        head=$(gum style --bold --foreground "$CK_ACCENT" "$title")$'\n'$(gum style --foreground "$CK_SUBTEXT" "$subtitle")
        if [ ${#rows[@]} -gt 0 ]; then
            body=$'\n'$(printf '%s\n' "${rows[@]}" | gum style --foreground "$CK_TEXT" --width "$inner")
        fi
        echo
        gum style --border rounded --border-foreground "$CK_ACCENT" --padding "0 2" --width "$(( inner + 4 ))" "$head$body"
    else
        echo
        echo "== $title =="
        echo "   $subtitle"
        [ ${#rows[@]} -gt 0 ] && printf '   %s\n' "${rows[@]}"
    fi
}

# ui_summary <start-epoch>: elapsed time plus every ui_warn of the run.
ui_summary() {
    local elapsed=$(( $(date +%s) - $1 )) took
    took="$((elapsed / 60))m $((elapsed % 60))s"
    echo
    if [ ${#CK_WARNINGS[@]} -eq 0 ]; then
        printf '%s%s✓ Done in %s, no warnings.%s\n' "$CK_BOLD" "$CK_C_OK" "$took" "$CK_RESET"
    else
        printf '%s%s! Done in %s with %d warning(s):%s\n' "$CK_BOLD" "$CK_C_WARN" "$took" "${#CK_WARNINGS[@]}" "$CK_RESET"
        local w
        for w in "${CK_WARNINGS[@]}"; do
            printf '  %s•%s %s\n' "$CK_C_WARN" "$CK_RESET" "$w"
        done
    fi
}

# --- Interaction ------------------------------------------------------------

# ui_confirm <question> [yes|no]: returns 0 for yes. Non-interactive -> default.
ui_confirm() {
    local q=$1 def=${2:-yes}
    if ck_interactive; then
        local flag=--default=true
        [ "$def" = no ] && flag=--default=false
        gum confirm "$flag" "$q"
        return
    fi
    if [ -t 0 ]; then
        local hint="[Y/n]" ans
        [ "$def" = no ] && hint="[y/N]"
        read -r -p "  $q $hint " ans
        ans=${ans:-$def}
        [[ "$ans" =~ ^[Yy] ]]
        return
    fi
    [ "$def" = yes ]
}

# ui_input <prompt> [default] [placeholder]: prints the answer.
ui_input() {
    local prompt=$1 def=${2:-} placeholder=${3:-}
    if ck_interactive; then
        gum input --header "$prompt" --value "$def" --placeholder "$placeholder"
    elif [ -t 0 ]; then
        local ans
        read -r -p "  $prompt [${def}] " ans
        echo "${ans:-$def}"
    else
        echo "$def"
    fi
}

# ui_choose <header> <option>...: one option, printed. Non-interactive -> first.
ui_choose() {
    local header=$1
    shift
    if ck_interactive; then
        gum choose --header "$header" "$@"
    else
        echo "$1"
    fi
}

# ui_pick <header> <result-array> <tag> <label> <on|off> ...
# (Internals are _ck_-prefixed so no caller's result-array name can collide.)
# Multi-select. Stores the chosen tags in <result-array>; returns 1 if the
# user cancelled (Esc / Ctrl-C). Items start ticked when <on>. Without a
# terminal, the <on> items are the answer, so scripts stay unattended-safe.
ui_pick() {
    local header=$1
    local -n _ck_out=$2
    shift 2
    local _ck_tags=() _ck_labels=() _ck_states=()
    while [ $# -ge 3 ]; do
        _ck_tags+=("$1") _ck_labels+=("$2") _ck_states+=("$3")
        shift 3
    done
    _ck_out=()

    local i
    if ck_interactive; then
        # Show "tag  label", aligned; map the picked lines back to tags.
        local _ck_width=0 _ck_lines=() _ck_selected=() _ck_picked
        for i in "${!_ck_tags[@]}"; do
            [ ${#_ck_tags[$i]} -gt "$_ck_width" ] && _ck_width=${#_ck_tags[$i]}
        done
        for i in "${!_ck_tags[@]}"; do
            if [ -n "${_ck_labels[$i]}" ]; then
                _ck_lines+=("$(printf "%-${_ck_width}s  %s" "${_ck_tags[$i]}" "${_ck_labels[$i]}")")
            else
                _ck_lines+=("${_ck_tags[$i]}")
            fi
            [ "${_ck_states[$i]}" = on ] && _ck_selected+=("${_ck_lines[$i]}")
        done
        local _ck_sel_arg
        _ck_sel_arg=$(IFS=,; echo "${_ck_selected[*]}")
        _ck_picked=$(gum choose --no-limit --height 20 \
            --header "$header" \
            --selected "$_ck_sel_arg" "${_ck_lines[@]}") || return 1
        local _ck_line
        while IFS= read -r _ck_line; do
            [ -z "$_ck_line" ] && continue
            for i in "${!_ck_lines[@]}"; do
                [ "${_ck_lines[$i]}" = "$_ck_line" ] && _ck_out+=("${_ck_tags[$i]}")
            done
        done <<< "$_ck_picked"
        return 0
    fi

    for i in "${!_ck_tags[@]}"; do
        [ "${_ck_states[$i]}" = on ] && _ck_out+=("${_ck_tags[$i]}")
    done
    return 0
}

# ui_filter <header> < lines: fuzzy-pick one line from stdin.
ui_filter() {
    if ck_interactive; then
        gum filter --header "$1" --height 15
    else
        head -1
    fi
}

# --- Work -------------------------------------------------------------------

# ui_spin <title> <command> [args...]
# Runs the command behind a spinner and prints a ✓/✗ line with the elapsed
# time. Output is captured; on failure it is replayed so nothing is lost.
ui_spin() {
    local title=$1
    shift
    local log rc=0 start
    log=$(mktemp)
    start=$(date +%s)
    if ck_has_gum && [ "$CK_COLOR" = 1 ]; then
        gum spin --title " $title" -- bash -c '"$@" > "$0" 2>&1' "$log" "$@" || rc=$?
    else
        ui_info "$title"
        "$@" > "$log" 2>&1 || rc=$?
    fi
    local took=$(( $(date +%s) - start ))
    if [ "$rc" -eq 0 ]; then
        printf '  %s✓%s %s %s(%ss)%s\n' "$CK_C_OK" "$CK_RESET" "$title" "$CK_C_MUTED" "$took" "$CK_RESET"
    else
        printf '  %s✗%s %s %s(exit %d)%s\n' "$CK_C_ERR" "$CK_RESET" "$title" "$CK_C_MUTED" "$rc" "$CK_RESET"
        sed 's/^/      /' "$log" | tail -n 30 >&2
    fi
    rm -f "$log"
    return "$rc"
}

# ui_table < csv: first row is the header. Rounded table, or aligned columns.
ui_table() {
    if ck_has_gum && [ "$CK_COLOR" = 1 ]; then
        gum table --print --separator ","
    else
        column -t -s,
    fi
}
