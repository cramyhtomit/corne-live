from dataclasses import dataclass


@dataclass(frozen=True)
class MatrixPosition:
    row: int
    column: int


@dataclass(frozen=True)
class PhysicalKey:
    position: MatrixPosition
    x: float
    y: float


@dataclass(frozen=True)
class Keymap:
    keys: tuple[PhysicalKey, ...]
    layers: tuple[dict[MatrixPosition, str], ...]
    tapping_term_ms: int = 200

    def code(self, position: MatrixPosition, layer: int) -> str:
        return self.resolve(position, {0, layer})

    def resolve(self, position: MatrixPosition, active_layers: set[int]) -> str:
        for layer in sorted(active_layers, reverse=True):
            code = self.layers[layer].get(position, "KC_NO")
            if code not in {"KC_TRNS", "KC_TRANSPARENT"} or layer == 0:
                return code
        return "KC_NO"

    def label(self, position: MatrixPosition, layer: int, active_layers: set[int] | None = None) -> str:
        code = self.resolve(position, active_layers if active_layers is not None else {0, layer})
        aliases = {
            "NO": "—", "TRNS": "↓", "TRANSPARENT": "↓",
            "ESCAPE": "Esc", "BSPACE": "Bksp", "SPACE": "Space",
            "ENTER": "Enter", "LSHIFT": "LShift", "RSHIFT": "RShift",
            "LCTRL": "LCtrl", "RCTRL": "RCtrl", "CAPSLOCK": "Caps",
            "LALT": "LAlt", "RALT": "RAlt", "LGUI": "LGui", "RGUI": "RGui",
            "SCOLON": ";", "COMMA": ",", "DOT": ".", "SLASH": "/",
            "QUOTE": "'", "MINUS": "-", "EQUAL": "=", "GRAVE": "`",
            "LBRACKET": "[", "RBRACKET": "]", "BSLASH": "\\",
        }
        if "(" in code and code.endswith(")") and "(KC_" in code:
            action, argument = code.split("(", 1)
            argument = argument[:-1].removeprefix("KC_")
            return f"{action}\n{aliases.get(argument, argument)}"
        code = code.removeprefix("KC_")
        return aliases.get(code, code)
