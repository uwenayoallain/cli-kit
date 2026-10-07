# cli-kit

One look for every shell script: [gum](https://github.com/charmbracelet/gum)
(Charm's Bubble Tea + Lip Gloss + Huh, as a single binary) themed with
[Catppuccin](https://catppuccin.com), plus zero-cost ANSI helpers for log lines.

```bash
. ~/projects/personal/cli-kit/ui.sh

ui_banner "Deploy" "staging · 3 services" "Branch" "main"
ui_step "Build"
ui_spin "Compiling" make build          # spinner, then ✓/✗ with elapsed time
ui_ok "Built"; ui_warn "Cache was cold"  # warnings are repeated by ui_summary
ui_confirm "Ship it?" && ui_info "Shipping"
picked=(); ui_pick "Targets" picked web "Frontend" on api "Backend" on
printf 'Name,State\nweb,up\napi,up\n' | ui_table
ui_summary "$started"
```

Run `./demo` in a terminal for the tour.

## Flavors

`CK_FLAVOR=mocha` (default, matches the terminal) or `CK_FLAVOR=frappe`.
Set it in `~/.bashrc` to switch every script at once. `CK_ACCENT` overrides
the accent color (default: mauve).

`theme.sh` also exports `GUM_*` defaults, so plain `gum choose`/`gum confirm`
calls anywhere pick up the theme too.

## Behaviour without a terminal

No TTY, `NO_COLOR`, `CK_PLAIN=1`, or no gum: output turns plain and prompts
take their defaults (pickers return the items marked `on`), so the same
script runs unattended from cron, systemd or CI.

## Speed

gum costs ~40 ms per call, so it is only used where it earns that: prompts,
pickers, spinners, boxes, tables. Status lines (`ui_ok`, `ui_info`, `ui_warn`,
`ui_err`, `ui_dry`, `ui_note`) are pure `printf`.

## Getting gum

`./install-gum` uses an existing gum, then Homebrew, then the GitHub release
binary into `~/.local/bin` (no root), so even a fresh machine's very first
screen can use it.
