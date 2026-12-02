# python-banner

[![CI](https://github.com/zinuhe/python-banner/actions/workflows/ci.yml/badge.svg)](https://github.com/zinuhe/python-banner/actions/workflows/ci.yml)

Shows a message as a full-screen big-letter banner in the terminal. Pick the text, colors, font, size, brightness and blinking from an interactive menu, or pass everything as command-line flags.

Requires Python 3.11+ and a terminal with curses support (macOS / Linux).

## Install
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

## Install as a command
```bash
.venv/bin/pip install .
.venv/bin/banner "HELLO"   # same as banner.py
```

## Usage
Run without arguments to open the interactive menu (defaults are preselected):
```bash
.venv/bin/python banner.py
```

Or pass everything on the command line (skips the menu):
```bash
.venv/bin/python banner.py "HELLO WORLD" --fg green --bg black --blink --blink-interval 0.3
echo "text from stdin" | .venv/bin/python banner.py
```

| Option | Default | Description |
|---|---|---|
| `message` | menu / stdin | Banner text |
| `--fg` | white | Font color (`black red green yellow blue magenta cyan white`, or `bright-*`) |
| `--bg` | black | Background color |
| `--font` | banner3 | pyfiglet font |
| `--brightness` | normal | Font brightness: `dim`, `normal` or `bright` |
| `--size` | auto | Size multiplier: `auto` fills the screen, or `1`-`6` |
| `--blink` | off | Make the text blink |
| `--blink-interval` | 0.5 | Seconds between toggles |

Menu: `Up/Down` move, `Left/Right` change a value, `Enter` start, `Esc` quit.
On a color field you can also type a name to search (e.g. `bri`, `cyan`); `Left/Right` then cycles the matches.
Banner: `q` / `Esc` quit (or go back to the menu), `Ctrl+C` quit.
If the text doesn't fit, it is split into lines and smaller fonts are used.

## Examples

What the text looks like with the default font (`banner3`) at size `1x`. With `Size: Auto` (the default) the banner is enlarged to fill the screen.

`banner.py "HELLO"`
```
##     ## ######## ##       ##        #######
##     ## ##       ##       ##       ##     ##
##     ## ##       ##       ##       ##     ##
######### ######   ##       ##       ##     ##
##     ## ##       ##       ##       ##     ##
##     ## ##       ##       ##       ##     ##
##     ## ######## ######## ########  #######
```

`banner.py "GAME OVER"`
```
 ######      ###    ##     ## ########     #######  ##     ## ######## ########
##    ##    ## ##   ###   ### ##          ##     ## ##     ## ##       ##     ##
##         ##   ##  #### #### ##          ##     ## ##     ## ##       ##     ##
##   #### ##     ## ## ### ## ######      ##     ## ##     ## ######   ########
##    ##  ######### ##     ## ##          ##     ##  ##   ##  ##       ##   ##
##    ##  ##     ## ##     ## ##          ##     ##   ## ##   ##       ##    ##
 ######   ##     ## ##     ## ########     #######     ###    ######## ##     ##
```

`banner.py "Welcome"`
```
##      ## ######## ##        ######   #######  ##     ## ########
##  ##  ## ##       ##       ##    ## ##     ## ###   ### ##
##  ##  ## ##       ##       ##       ##     ## #### #### ##
##  ##  ## ######   ##       ##       ##     ## ## ### ## ######
##  ##  ## ##       ##       ##       ##     ## ##     ## ##
##  ##  ## ##       ##       ##    ## ##     ## ##     ## ##
 ###  ###  ######## ########  ######   #######  ##     ## ########
```

## Tests
```bash
.venv/bin/pytest
```

## License
MIT, see [LICENSE](LICENSE).
