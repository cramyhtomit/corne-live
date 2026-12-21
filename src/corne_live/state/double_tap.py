"""Detect two short, unmodified taps from the selected keyboard."""

from dataclasses import dataclass, field

from corne_live.keymap.model import MatrixPosition
from corne_live.state.keypress import ALIASES, SCAN_CODES


def shortcut_code(value: str) -> str:
    code = value.strip().upper().removeprefix("KC_")
    code = ALIASES.get(code, code)
    if code and code not in SCAN_CODES.values():
        raise ValueError("Monitor switch key must be a supported basic keycode, or empty to disable.")
    return code


@dataclass
class DoubleTap:
    interval: float = 0.4
    max_hold: float = 0.25
    held: set[int | MatrixPosition] = field(default_factory=set, init=False)
    started: float | None = field(default=None, init=False)
    first_release: float | None = field(default=None, init=False)

    def reset(self):
        self.held.clear()
        self.started = None
        self.first_release = None

    def observe(self, held: set[int | MatrixPosition], matches: bool, now: float) -> bool:
        if held == self.held:
            return False
        previous = self.held
        self.held = set(held)
        if held:
            if not previous and len(held) == 1 and matches:
                self.started = now
            else:
                self.started = None
                self.first_release = None
            return False
        started = self.started
        self.started = None
        if started is None or now - started > self.max_hold:
            self.first_release = None
            return False
        if self.first_release is not None and now - self.first_release <= self.interval:
            self.first_release = None
            return True
        self.first_release = now
        return False
