#!/usr/bin/env python3
import io
import unittest
from typing import TextIO, cast

from simple_term_menu import TerminalMenu


def _make_menu() -> TerminalMenu:
    # Build a `TerminalMenu` without running `__init__`, which would try to open `/dev/tty`. This keeps the
    # test hermetic and deterministic while still exercising the real `_clear_menu` method.
    menu = TerminalMenu.__new__(TerminalMenu)
    menu._codename_to_terminal_code = {
        "cursor_up": "U",
        "cursor_down": "C",
        "delete_line": "D",
    }
    menu._title_lines = ()
    return menu


class ClearMenuPreconditionTest(unittest.TestCase):
    def test_clear_menu_without_prior_paint_is_a_noop(self) -> None:
        # Regression test for https://github.com/IngoMeyer441/simple-term-menu/issues/78
        #
        # `_clear_menu` is always invoked from the `finally` block of `show`, even when the menu was never
        # painted -- for example when `_paint_menu` raises before it can assign
        # `_previous_displayed_menu_height`. Previously `_clear_menu` asserted that
        # `_previous_displayed_menu_height is not None`, so this situation raised an `AssertionError` that
        # masked the original exception. The guard now makes `_clear_menu` a no-op when nothing was painted.
        menu = _make_menu()
        menu._clear_menu_on_exit = True
        tty_out = io.StringIO()
        menu._tty_out = cast(TextIO, tty_out)
        # `_previous_displayed_menu_height` is `None` until the first successful `_paint_menu`.
        menu._previous_displayed_menu_height = None
        # Must not raise `AssertionError` (the bug) and must not write any clearing sequences.
        menu._clear_menu()
        self.assertEqual(tty_out.getvalue(), "")

    def test_clear_menu_after_paint_still_clears(self) -> None:
        # Once the menu has been painted, `_clear_menu` must still emit the clearing sequence, so the guard
        # does not silently break normal teardown.
        menu = _make_menu()
        menu._clear_menu_on_exit = True
        tty_out = io.StringIO()
        menu._tty_out = cast(TextIO, tty_out)
        menu._previous_displayed_menu_height = 3
        menu._clear_menu()
        # With `clear_menu_on_exit=True` and no title lines, `_clear_menu` writes
        # `(_previous_displayed_menu_height + 1)` `delete_line` sequences.
        self.assertEqual(tty_out.getvalue(), "D" * 4)


if __name__ == "__main__":
    unittest.main()
