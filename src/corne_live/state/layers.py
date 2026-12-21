"""Best-effort layer inference from successive physical switch snapshots."""

from dataclasses import dataclass, field
import re

from corne_live.keymap.model import Keymap, MatrixPosition


@dataclass
class LayerInference:
    keymap: Keymap
    initial_layer: int = 0
    pressed: set[MatrixPosition] = field(default_factory=set, init=False)
    toggled: set[int] = field(default_factory=set, init=False)
    # A held layer key retains the action assigned when it was pressed.
    momentary: dict[MatrixPosition, tuple[int, float]] = field(default_factory=dict, init=False)
    ready: bool = field(default=False, init=False)

    def __post_init__(self):
        self.reset(self.initial_layer)

    def reset(self, initial_layer: int) -> None:
        self.pressed.clear()
        self.momentary.clear()
        self.toggled = {initial_layer} - {0}
        self.ready = False

    def active_layers(self, now: float) -> set[int]:
        return {0} | self.toggled | {layer for layer, deadline in self.momentary.values() if now >= deadline}

    def observe(self, pressed: set[MatrixPosition], now: float) -> set[int]:
        if not self.ready:
            self.pressed = set(pressed)
            self.ready = not pressed
            return self.active_layers(now)
        for position in self.pressed - pressed:
            self.momentary.pop(position, None)
        for position in sorted(pressed - self.pressed, key=lambda key: (key.row, key.column)):
            code = self.keymap.resolve(position, self.active_layers(now))
            layer_tap = re.fullmatch(r"LT(\d+)\(.+\)", code)
            action = re.fullmatch(r"(MO|TG)\((\d+)\)", code)
            if layer_tap:
                layer = int(layer_tap[1])
                if layer < len(self.keymap.layers):
                    self.momentary[position] = (layer, now + self.keymap.tapping_term_ms / 1000)
            elif action:
                layer = int(action[2])
                if not 0 < layer < len(self.keymap.layers):
                    continue
                if action[1] == "MO":
                    self.momentary[position] = (layer, now)
                else:
                    self.toggled.symmetric_difference_update({layer})
        self.pressed = set(pressed)
        return self.active_layers(now)
