from corne_live.keymap.fixture import synthetic_keymap
from corne_live.keymap.model import MatrixPosition


def test_synthetic_layout_has_42_unique_keys():
    keymap = synthetic_keymap()
    positions = {key.position for key in keymap.keys}
    assert len(keymap.keys) == len(positions) == 42
    assert all(set(layer) == positions for layer in keymap.layers)


def test_manual_layers_resolve_transparent_keys_to_base():
    keymap = synthetic_keymap()
    assert keymap.label(MatrixPosition(0, 1), 0) == "Q"
    assert keymap.label(MatrixPosition(0, 1), 1) == "1"
    assert keymap.label(MatrixPosition(0, 1), 2) == "Q"
    assert keymap.label(MatrixPosition(1, 7), 2) == "LEFT"
