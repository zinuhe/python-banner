#!/usr/bin/env python3
"""Show a message as a full-screen big-letter banner."""
import argparse
import curses
import os
import sys
import time

import pyfiglet

BASE_COLORS = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
SIZES = ["auto", "1", "2", "3", "4", "5", "6"]
BRIGHTNESS = ["dim", "normal", "bright"]
COLORS = BASE_COLORS + [f"bright-{c}" for c in BASE_COLORS]


def color_index(name):
    """Color name -> curses index (0-15)."""
    if name.startswith("bright-"):
        return BASE_COLORS.index(name[7:]) + 8
    return BASE_COLORS.index(name)


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Full-screen text banner.")
    p.add_argument("message", nargs="?",
                   help="Text (if missing: stdin, or the interactive menu on a terminal)")
    p.add_argument("--fg", choices=COLORS, default="white", help="Font color")
    p.add_argument("--bg", choices=COLORS, default="black", help="Background color")
    p.add_argument("--font", default="banner3", help="pyfiglet font (default: banner3)")
    p.add_argument("--brightness", choices=BRIGHTNESS, default="normal",
                   help="Font brightness: dim, normal or bright (default: normal)")
    p.add_argument("--size", choices=SIZES, default="auto",
                   help="Size multiplier: auto fills the screen (default: auto)")
    p.add_argument("--blink", action="store_true", help="Make the text blink")
    p.add_argument("--blink-interval", type=float, default=0.5,
                   help="Seconds between blink toggles (default: 0.5)")
    args = p.parse_args(argv)
    if args.blink_interval <= 0:
        p.error("--blink-interval must be greater than 0")
    args.use_menu = False
    if args.message is None:
        if sys.stdin.isatty():
            args.use_menu = True  # no message: ask for it in the menu
            args.message = "HOLA"
        else:
            args.message = sys.stdin.read()
    args.message = args.message.strip()
    if not args.message:
        p.error("the message is empty")
    return args


def _wrap_words(words, n_lines):
    """Split words into n_lines lines balanced by length."""
    n_lines = min(n_lines, len(words))
    total = sum(len(w) for w in words) + len(words) - 1
    target = total / n_lines
    lines, cur = [], []
    for w in words:
        cur_len = len(" ".join(cur + [w]))
        if cur and cur_len > target and len(lines) < n_lines - 1:
            lines.append(" ".join(cur))
            cur = [w]
        else:
            cur.append(w)
    lines.append(" ".join(cur))
    return lines


def _render(text, font, width):
    try:
        out = pyfiglet.figlet_format(text, font=font, width=10_000)
    except pyfiglet.FontNotFound:
        return None
    lines = out.rstrip("\n").split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def _candidates(text, width, height, fonts):
    """Yield (lines, max_scale) for each font / line-wrap that fits at 1x.

    max_scale is a float: how much the banner can grow before touching the screen edge.
    """
    words = text.split()
    seen = set()
    for f in fonts:
        for n in range(1, len(words) + 1):
            blocks = []
            for chunk in _wrap_words(words, n):
                r = _render(chunk, f, width)
                if r is None:
                    break
                blocks.append(r)
            else:
                lines = [l for b in blocks for l in b + [""]][:-1]
                if not lines or tuple(lines) in seen:
                    continue
                seen.add(tuple(lines))
                k = min(width / max(len(l) for l in lines), height / len(lines))
                if k >= 1:
                    yield lines, k


def scale_lines(lines, k):
    """Enlarge a banner k times (each character becomes a k x k block)."""
    return ["".join(c * k for c in l) for l in lines for _ in range(k)]


def resample(lines, f):
    """Enlarge a banner by a fractional factor f (nearest neighbour, proportions kept)."""
    w = max(len(l) for l in lines)
    padded = [l.ljust(w) for l in lines]
    return ["".join(padded[int(y / f)][int(x / f)] for x in range(int(w * f)))
            for y in range(int(len(lines) * f))]


def build_banner(text, width, height, font, scale=None):
    """Return the banner lines that fit in width x height.

    scale=None (auto) picks the font / wrap with the largest fractional size, so
    the banner fills almost the whole screen; an int asks for that exact size
    multiplier, or the biggest one that fits. Tries the requested font, then
    standard/small, with 1..N lines of words. If nothing fits, plain text.
    """
    fonts = list(dict.fromkeys([font, "standard", "small"]))
    everything = []
    for f in fonts:  # the chosen font wins; others are only fallbacks when it can't fit
        cands = list(_candidates(text, width, height, [f]))
        everything += cands
        if scale is None and cands:
            lines, k = max(cands, key=lambda c: c[1])
            return resample(lines, k)
        ok = [c for c in cands if int(c[1]) >= (scale or 1)]
        if scale is not None and ok:
            return scale_lines(ok[0][0], scale)
    if not everything:
        return _wrap_words(text.split(), 1) if len(text) <= width else [text[:width]]
    lines, k = max(everything, key=lambda c: c[1])
    return scale_lines(lines, min(int(k), scale or int(k)))


FONTS = ["banner3", "standard", "small", "big", "slant", "block", "doom", "starwars", "3-d"]
INTERVALS = [0.2, 0.3, 0.5, 1.0, 2.0]


def search_colors(query):
    """Color names matching a typed query: prefix matches first, then substring."""
    q = query.lower().strip().replace(" ", "-")
    if not q:
        return []
    return ([c for c in COLORS if c.startswith(q)]
            + [c for c in COLORS if q in c and not c.startswith(q)])


def cycle(options, current, delta):
    """Next/previous option in the list, wrapping around."""
    i = options.index(current) if current in options else 0
    return options[(i + delta) % len(options)]


def edit_text(text, key, fresh):
    """Apply a key to the text field. Returns (text, fresh).

    The first character typed replaces the default value.
    """
    if key in (curses.KEY_BACKSPACE, "\x7f", "\b"):
        return ("" if fresh else text[:-1]), False
    if key == "\x15":  # Ctrl+U
        return "", False
    if isinstance(key, str) and key.isprintable():
        return (key if fresh else text + key), False
    return text, fresh


def with_brightness(attr, level):
    """Apply dim / normal / bright to a curses attribute."""
    attr &= ~(curses.A_BOLD | curses.A_DIM)
    return attr | {"dim": curses.A_DIM, "bright": curses.A_BOLD}.get(level, 0)


def safe_add(win, y, x, text, attr=0):
    try:
        win.addstr(y, x, text, attr)
    except curses.error:
        pass


def init_color_pair(n, fg_name, bg_name):
    fg, bg = color_index(fg_name), color_index(bg_name)
    bold = False
    if curses.COLORS < 16:
        bold = fg >= 8
        fg, bg = fg % 8, bg % 8
    curses.init_pair(n, fg, bg)
    return curses.color_pair(n) | (curses.A_BOLD if bold else 0)


def menu(stdscr, cfg):
    """Settings menu. Returns the ready cfg dict, or None to quit."""
    stdscr.timeout(-1)
    stdscr.bkgd(" ", curses.color_pair(0))
    fields = [("message", "Text"), ("fg", "Font color"), ("bg", "Background color"),
              ("brightness", "Font brightness"),
              ("font", "Font"), ("size", "Size"), ("blink", "Blink"),
              ("blink_interval", "Blink interval (s)")]
    start, quit_ = len(fields), len(fields) + 1
    options = {"fg": COLORS, "bg": COLORS, "font": FONTS, "brightness": BRIGHTNESS, "size": SIZES, "blink_interval": INTERVALS}
    sel, fresh, query = 0, True, ""
    while True:
        preview = init_color_pair(2, cfg["fg"], cfg["bg"])
        stdscr.erase()
        safe_add(stdscr, 1, 2, "BANNER", curses.A_BOLD)
        safe_add(stdscr, 2, 2, "Up/Down: move   Left/Right: change   Enter: start   Esc: quit", curses.A_DIM)
        text_cursor = None
        for i, (name, lab) in enumerate(fields):
            y, on = 4 + i, sel == i
            safe_add(stdscr, y, 0, "> " if on else "  ", curses.A_BOLD)
            safe_add(stdscr, y, 2, f"{lab:<19}", curses.A_BOLD)
            if name == "message":
                # Brackets mark an editable field; while editing, the default text is
                # highlighted (typing replaces it) and the terminal cursor shows.
                safe_add(stdscr, y, 22, "[ ")
                safe_add(stdscr, y, 24, cfg["message"], curses.A_REVERSE if on and fresh else curses.A_UNDERLINE)
                safe_add(stdscr, y, 24 + len(cfg["message"]), " ]")
                text_cursor = (y, 24 + len(cfg["message"]))
                continue
            val = {"blink": "Yes" if cfg["blink"] else "No", "size": "Auto" if cfg["size"] == "auto"
                   else cfg["size"] + "x", "brightness": cfg["brightness"].capitalize()}.get(name, str(cfg[name]))
            safe_add(stdscr, y, 22, f" {'< ' if on else ''}{val}{' >' if on else ''} ",
                     curses.A_REVERSE if on else 0)
        safe_add(stdscr, 4 + start + 1, 2, "[ Start ]", curses.A_REVERSE if sel == start else curses.A_BOLD)
        safe_add(stdscr, 4 + quit_ + 1, 2, "[ Quit ]", curses.A_REVERSE if sel == quit_ else curses.A_BOLD)
        safe_add(stdscr, 4 + quit_ + 3, 2, f" {cfg['message'][:30] or ' '} ",
                 with_brightness(preview, cfg["brightness"]))
        hint_y = 4 + quit_ + 5
        cur_name = fields[sel][0] if sel < start else None
        if sel == 0:
            safe_add(stdscr, hint_y, 2,
                     "Editing text: type to replace it, Backspace deletes, Ctrl+U clears", curses.A_DIM)
            curses.curs_set(1)
            stdscr.move(*text_cursor)
        else:
            curses.curs_set(0)
        if cur_name in ("fg", "bg"):
            matches = search_colors(query)
            placeholder = "(type a name, e.g. bri or cyan)"
            safe_add(stdscr, hint_y, 2, f"Search color: {query or placeholder}", curses.A_DIM)
            if query:
                safe_add(stdscr, hint_y + 1, 2, "Matches: " + (", ".join(matches[:8]) or "none")
                         + "   (Left/Right cycles matches, Backspace edits)", curses.A_DIM)
        stdscr.refresh()

        try:
            key = stdscr.get_wch()
        except curses.error:
            continue
        if key == curses.KEY_RESIZE:
            continue
        if key == "\x1b":
            return None
        if key in (curses.KEY_DOWN, "\t"):
            sel, fresh, query = (sel + 1) % (quit_ + 1), False, ""
        elif key == curses.KEY_UP:
            sel, fresh, query = (sel - 1) % (quit_ + 1), False, ""
        elif key in ("\n", "\r", curses.KEY_ENTER):
            if sel == quit_:
                return None
            if cfg["message"].strip():
                return cfg
            sel = 0
        elif sel == 0:
            cfg["message"], fresh = edit_text(cfg["message"], key, fresh)
        elif cur_name in ("fg", "bg") and (
                (isinstance(key, str) and key.isprintable() and key != " ")
                or key in (curses.KEY_BACKSPACE, "\x7f", "\b")):
            query = query + key if isinstance(key, str) and key.isprintable() else query[:-1]
            m = search_colors(query)
            if m:
                cfg[cur_name] = m[0]
        elif key in (curses.KEY_LEFT, curses.KEY_RIGHT, " ") and cur_name:
            d = -1 if key == curses.KEY_LEFT else 1
            if cur_name == "blink":
                cfg["blink"] = not cfg["blink"]
            elif cur_name in ("fg", "bg") and query and search_colors(query):
                cfg[cur_name] = cycle(search_colors(query), cfg[cur_name], d)
            else:
                cfg[cur_name] = cycle(options[cur_name], cfg[cur_name], d)


def show_banner(stdscr, cfg, hint):
    """Show the banner until q / Esc is pressed."""
    curses.curs_set(0)
    base = init_color_pair(1, cfg["fg"], cfg["bg"])
    attr = with_brightness(base, cfg["brightness"])
    stdscr.bkgd(" ", base & ~curses.A_BOLD)
    stdscr.timeout(int(cfg["blink_interval"] * 1000) if cfg["blink"] else 200)

    visible, last_toggle, cache = True, time.monotonic(), None
    while True:
        h, w = stdscr.getmaxyx()
        if cache is None or cache[0] != (h, w):
            cache = ((h, w), build_banner(cfg["message"], w - 1, max(1, h - 2), cfg["font"],
                         None if cfg["size"] == "auto" else int(cfg["size"])))
        lines = cache[1]
        stdscr.erase()
        if visible:
            top = max(0, (h - 1 - len(lines)) // 2)
            for i, line in enumerate(lines[: h - 1]):
                safe_add(stdscr, top + i, max(0, (w - 1 - len(line)) // 2), line[: w - 1], attr)
        safe_add(stdscr, h - 1, 1, hint[: w - 2], base)  # fixed help line, does not blink
        stdscr.refresh()
        key = stdscr.getch()
        if key in (ord("q"), ord("Q"), 27):
            return
        if cfg["blink"] and time.monotonic() - last_toggle >= cfg["blink_interval"] * 0.9:
            visible = not visible
            last_toggle = time.monotonic()


def run(stdscr, args):
    curses.curs_set(0)
    curses.start_color()
    curses.use_default_colors()
    cfg = {"message": args.message, "fg": args.fg, "bg": args.bg, "font": args.font,
           "size": args.size, "brightness": args.brightness, "blink": args.blink, "blink_interval": args.blink_interval}
    if not args.use_menu:
        show_banner(stdscr, cfg, "q / Esc: quit")
        return
    while True:
        cfg = menu(stdscr, cfg)
        if cfg is None:
            return
        show_banner(stdscr, cfg, "q / Esc: back to menu   Ctrl+C: quit")


def main(argv=None):
    args = parse_args(argv)
    if not sys.stdout.isatty():
        sys.exit("banner.py needs an interactive terminal (stdout is not a TTY).")
    os.environ.setdefault("ESCDELAY", "25")
    try:
        curses.wrapper(run, args)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
