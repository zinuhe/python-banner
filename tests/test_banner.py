import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import banner


def test_defaults():
    a = banner.parse_args(["HOLA"])
    assert (a.message, a.fg, a.bg, a.font, a.blink, a.blink_interval) == (
        "HOLA", "white", "black", "banner3", False, 0.5)


def test_all_flags():
    a = banner.parse_args(["X", "--fg", "bright-red", "--bg", "blue", "--blink",
                           "--blink-interval", "0.2", "--font", "small"])
    assert a.fg == "bright-red" and a.bg == "blue" and a.blink and a.blink_interval == 0.2


def test_invalid_color():
    with pytest.raises(SystemExit):
        banner.parse_args(["X", "--fg", "pink"])


def test_invalid_interval():
    with pytest.raises(SystemExit):
        banner.parse_args(["X", "--blink-interval", "0"])


def test_color_index():
    assert banner.color_index("red") == 1
    assert banner.color_index("bright-red") == 9


def test_banner_fits():
    lines = banner.build_banner("HOLA", 120, 30, "banner3")
    assert len(lines) <= 30 and max(len(l) for l in lines) <= 120


def test_banner_wraps_and_shrinks():
    lines = banner.build_banner("hola mundo largo", 40, 20, "banner3")
    assert len(lines) <= 20 and max(len(l) for l in lines) <= 40


def test_banner_fallback_plain():
    assert banner.build_banner("hello", 6, 2, "banner3") == ["hello"]


def test_cycle_wraps():
    assert banner.cycle(["a", "b", "c"], "c", 1) == "a"
    assert banner.cycle(["a", "b", "c"], "a", -1) == "c"


def test_edit_text_first_key_replaces_default():
    assert banner.edit_text("HOLA", "x", True) == ("x", False)
    assert banner.edit_text("x", "y", False) == ("xy", False)
    assert banner.edit_text("xy", "\x7f", False) == ("x", False)
    assert banner.edit_text("xy", "\x15", False) == ("", False)


def test_no_message_on_tty_uses_menu(monkeypatch):
    monkeypatch.setattr(banner.sys.stdin, "isatty", lambda: True)
    a = banner.parse_args([])
    assert a.use_menu and a.message == "HOLA"
    assert not banner.parse_args(["X"]).use_menu


def test_search_colors():
    assert banner.search_colors("gr") == ["green", "bright-green"]
    assert banner.search_colors("bright r") == ["bright-red"]
    assert banner.search_colors("zzz") == [] and banner.search_colors("") == []
    assert banner.search_colors("cy")[0] == "cyan"


def test_size_auto_fills_and_fixed_scales():
    auto = banner.build_banner("HI", 120, 40, "banner3")
    one = banner.build_banner("HI", 120, 40, "banner3", 1)
    two = banner.build_banner("HI", 120, 40, "banner3", 2)
    assert len(auto) >= len(two) == 2 * len(one)
    assert max(len(l) for l in auto) <= 120 and len(auto) <= 40
    assert max(len(l) for l in two) == 2 * max(len(l) for l in one)


def test_fixed_size_too_big_falls_back_to_largest_that_fits():
    lines = banner.build_banner("HI", 60, 12, "banner3", 6)
    assert len(lines) <= 12 and max(len(l) for l in lines) <= 60


def test_size_arg():
    assert banner.parse_args(["X"]).size == "auto"
    assert banner.parse_args(["X", "--size", "3"]).size == "3"
    with pytest.raises(SystemExit):
        banner.parse_args(["X", "--size", "9"])


def test_auto_fills_almost_whole_screen():
    for text, w, h in [("HI", 120, 40), ("HELLO WORLD", 100, 30), ("hola mundo largo", 80, 25)]:
        lines = banner.build_banner(text, w, h, "banner3")
        width, height = max(len(l) for l in lines), len(lines)
        assert width <= w and height <= h
        assert max(width / w, height / h) >= 0.85


def test_auto_respects_chosen_font():
    import pyfiglet
    want = pyfiglet.figlet_format("HI", font="banner3", width=10_000).rstrip("\n").split("\n")
    chars = set("".join(want)) - {" "}
    got = banner.build_banner("HI", 120, 40, "banner3")
    assert set("".join(got)) - {" "} <= chars


def test_brightness_arg_and_attr():
    import curses
    assert banner.parse_args(["X"]).brightness == "normal"
    assert banner.parse_args(["X", "--brightness", "dim"]).brightness == "dim"
    with pytest.raises(SystemExit):
        banner.parse_args(["X", "--brightness", "ultra"])
    assert banner.with_brightness(0, "bright") == curses.A_BOLD
    assert banner.with_brightness(curses.A_BOLD, "dim") == curses.A_DIM
    assert banner.with_brightness(curses.A_BOLD, "normal") == 0
