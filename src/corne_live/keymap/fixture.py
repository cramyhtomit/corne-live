from .model import Keymap, MatrixPosition, PhysicalKey


def synthetic_keymap() -> Keymap:
    """Example positions and assignments for a 36+6 key Corne."""
    rows = (
        "ESC Q W E R T Y U I O P BSPC",
        "TAB A S D F G H J K L SCLN ENT",
        "LSFT Z X C V B N M COMM DOT SLSH RSFT",
    )
    keys = []
    base = {}
    stagger = (0.25, 0.12, 0, 0.08, 0.24, 0.38)
    for row, labels in enumerate(rows):
        for column, label in enumerate(labels.split()):
            position = MatrixPosition(row, column)
            offset = stagger[column if column < 6 else 11 - column]
            x = column + (1.0 if column >= 6 else 0)
            keys.append(PhysicalKey(position, x, row + offset))
            base[position] = f"KC_{label}"
    thumbs = ("LCTL", "MO(1)", "SPC", "ENT", "MO(2)", "RALT")
    for column, label, x in zip((3, 4, 5, 6, 7, 8), thumbs, (3.4, 4.4, 5.4, 6.6, 7.6, 8.6), strict=True):
        position = MatrixPosition(3, column)
        keys.append(PhysicalKey(position, x, 3.55))
        base[position] = f"KC_{label}" if not label.startswith("MO(") else label
    numbers = dict.fromkeys(base, "KC_TRNS")
    for column, label in enumerate("F1 1 2 3 4 5 6 7 8 9 0 F12".split()):
        numbers[MatrixPosition(0, column)] = f"KC_{label}"
    navigation = dict.fromkeys(base, "KC_TRNS")
    for column, label in enumerate("HOME LEFT DOWN UP RGHT END".split(), start=6):
        navigation[MatrixPosition(1, column)] = f"KC_{label}"
    return Keymap(tuple(keys), (base, numbers, navigation))
