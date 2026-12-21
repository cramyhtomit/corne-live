"""Read the Vial layout for the owner's 46-key Corne geometry."""

import json
from pathlib import Path

from .model import Keymap, MatrixPosition, PhysicalKey


def corne46_keys() -> tuple[PhysicalKey, ...]:
    keys = []
    stagger = (0.38, 0.38, 0.12, 0, 0.12, 0.25)
    for row in range(3):
        for column in range(6):
            keys.append(PhysicalKey(MatrixPosition(row, column), column, row + stagger[column]))
        for column in range(7, 12):
            keys.append(PhysicalKey(MatrixPosition(row, column), column + 2.5, row + stagger[12 - column]))
        keys.append(PhysicalKey(MatrixPosition(3, 9 + row), 14.5, row + stagger[0]))
    for row in range(2):
        keys.append(PhysicalKey(MatrixPosition(3, row), 6, row + 0.75))
        keys.append(PhysicalKey(MatrixPosition(row, 6), 8.5, row + 0.75))
    for column, x, y in zip(range(3, 9), (3.5, 4.6, 5.7, 8.8, 9.9, 11), (3.5, 3.65, 3.9, 3.9, 3.65, 3.5), strict=True):
        keys.append(PhysicalKey(MatrixPosition(3, column), x, y))
    return tuple(keys)


def load_vial(path: Path) -> Keymap:
    with path.open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError("Expected a Vial export object.")
    layers = data.get("layout")
    if not isinstance(layers, list) or not layers:
        raise ValueError("The export contains no layout layers.")

    keys = corne46_keys()
    positions = {key.position for key in keys}
    parsed = []
    for index, layer in enumerate(layers):
        if not isinstance(layer, list) or len(layer) != 4 or any(
            not isinstance(row, list) or len(row) != 12 for row in layer
        ):
            raise ValueError(f"Layer {index} must contain a 4×12 matrix.")
        assignments = {}
        for row, codes in enumerate(layer):
            for column, code in enumerate(codes):
                position = MatrixPosition(row, column)
                if position not in positions:
                    if code != -1:
                        raise ValueError(f"Unexpected physical position in layer {index}: {row},{column}.")
                    continue
                if type(code) is int and code >= 0:
                    assignments[position] = hex(code)
                elif isinstance(code, str) and code:
                    assignments[position] = code
                else:
                    raise ValueError(f"Invalid keycode in layer {index}: {row},{column}.")
        parsed.append(assignments)
    settings = data.get("settings")
    tapping_term = settings.get("7", 200) if isinstance(settings, dict) else 200
    if type(tapping_term) is not int or not 1 <= tapping_term <= 65535:
        tapping_term = 200
    return Keymap(keys, tuple(parsed), tapping_term)
