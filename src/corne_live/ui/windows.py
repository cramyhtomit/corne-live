"""Windows stacking control for the non-activating overlay."""

import ctypes as ct
from ctypes import wintypes as wt


def foreground_window() -> int | None:
    get_foreground_window = ct.windll.user32.GetForegroundWindow
    get_foreground_window.argtypes = []
    get_foreground_window.restype = wt.HWND
    return get_foreground_window()


def restore_topmost(hwnd: int) -> bool:
    set_window_pos = ct.windll.user32.SetWindowPos
    set_window_pos.argtypes = [wt.HWND, wt.HWND, ct.c_int, ct.c_int, ct.c_int, ct.c_int, wt.UINT]
    set_window_pos.restype = wt.BOOL
    hwnd_topmost = -1
    swp_nosize = 0x0001
    swp_nomove = 0x0002
    swp_noactivate = 0x0010
    return bool(set_window_pos(hwnd, hwnd_topmost, 0, 0, 0, 0,
                               swp_nosize | swp_nomove | swp_noactivate))
