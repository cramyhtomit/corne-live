from dataclasses import dataclass, field
import re

from corne_live.keymap.model import Keymap, MatrixPosition

# Windows scan code set 1, including E0 extended codes. These identify
# keyboard output usages independently of the active Windows text layout.
SCAN_CODES = dict(zip(range(0x02, 0x0C), "1234567890", strict=True))
SCAN_CODES.update(dict(zip(range(0x10, 0x1A), "QWERTYUIOP", strict=True)))
SCAN_CODES.update(dict(zip(range(0x1E, 0x27), "ASDFGHJKL", strict=True)))
SCAN_CODES.update(dict(zip(range(0x2C, 0x33), "ZXCVBNM", strict=True)))
SCAN_CODES.update({
    0x01: "ESCAPE", 0x0C: "MINUS", 0x0D: "EQUAL", 0x0E: "BSPACE", 0x0F: "TAB",
    0x1A: "LBRACKET", 0x1B: "RBRACKET", 0x1C: "ENTER", 0x1D: "LCTRL",
    0x27: "SCOLON", 0x28: "QUOTE", 0x29: "GRAVE", 0x2A: "LSHIFT", 0x2B: "BSLASH",
    0x33: "COMMA", 0x34: "DOT", 0x35: "SLASH", 0x36: "RSHIFT", 0x37: "KP_ASTERISK",
    0x38: "LALT", 0x39: "SPACE", 0x3A: "CAPSLOCK", 0x45: "NUMLOCK", 0x46: "SCROLLLOCK",
    0x57: "F11", 0x58: "F12", 0x147: "HOME", 0x148: "UP", 0x149: "PGUP",
    0x14B: "LEFT", 0x14D: "RIGHT", 0x14F: "END", 0x150: "DOWN", 0x151: "PGDOWN",
    0x152: "INSERT", 0x153: "DELETE", 0x11C: "KP_ENTER", 0x11D: "RCTRL",
    0x135: "KP_SLASH", 0x138: "RALT", 0x15B: "LGUI", 0x15C: "RGUI",
    0x47: "KP_7", 0x48: "KP_8", 0x49: "KP_9", 0x4A: "KP_MINUS",
    0x4B: "KP_4", 0x4C: "KP_5", 0x4D: "KP_6", 0x4E: "KP_PLUS",
    0x4F: "KP_1", 0x50: "KP_2", 0x51: "KP_3", 0x52: "KP_0", 0x53: "KP_DOT",
})
SCAN_CODES.update({0x3B + index: f"F{index + 1}" for index in range(10)})

ALIASES = {
    "ESC": "ESCAPE", "BSPC": "BSPACE", "ENT": "ENTER", "SPC": "SPACE",
    "LSFT": "LSHIFT", "RSFT": "RSHIFT", "LCTL": "LCTRL", "RCTL": "RCTRL",
    "SCLN": "SCOLON", "COMM": "COMMA", "SLSH": "SLASH", "RGHT": "RIGHT",
    "DEL": "DELETE", "PGDN": "PGDOWN", "CAPS": "CAPSLOCK",
}


def output_codes(assignment: str) -> set[str]:
    """Recognize direct output and the tap side of supported wrapper actions."""
    if assignment.startswith("KC_"):
        code = assignment[3:]
        return {ALIASES.get(code, code)}
    wrapper = re.fullmatch(r"(LT\d+|[LR](?:SFT|CTL|ALT|GUI)_T|[LR](?:SFT|CTL|ALT|GUI)|C_S|SGUI)\(KC_([A-Z0-9_]+)\)", assignment)
    if wrapper is None:
        return set()
    action, tap = wrapper.groups()
    codes = {ALIASES.get(tap, tap)}
    if action.endswith("_T"):
        modifier = action[:-2]
        codes.add(ALIASES.get(modifier, modifier))
    return codes


@dataclass
class PressState:
    keymap: Keymap
    layer: int = 0
    held: set[int] = field(default_factory=set)

    def event(self, scan_code: int, pressed: bool) -> None:
        if pressed:
            self.held.add(scan_code)
        else:
            self.held.discard(scan_code)

    def clear(self) -> None:
        self.held.clear()

    def highlights(self) -> set[MatrixPosition]:
        result = set()
        for scan in self.held:
            code = SCAN_CODES.get(scan)
            if code is None:
                continue
            candidates = [key.position for key in self.keymap.keys if code in output_codes(self.keymap.code(key.position, self.layer))]
            if len(candidates) == 1:
                result.add(candidates[0])
        return result
