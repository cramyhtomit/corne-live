import json

import pytest

from corne_live.keymap.model import MatrixPosition
from corne_live.keymap.vial import load_vial


def example_matrix():
    layer = [[f"KEY_{row}_{column}" for column in range(12)] for row in range(4)]
    layer[2][6] = -1
    layer[3][2] = -1
    return layer


def test_import_places_special_columns_and_thumbs(tmp_path):
    base = example_matrix()
    upper = example_matrix()
    upper[3][0] = "KC_TRNS"
    upper[3][9] = 4096
    path = tmp_path / "synthetic.vil"
    path.write_text(json.dumps({"layout": [base, upper]}))
    keymap = load_vial(path)
    keys = {key.position: key for key in keymap.keys}
    assert len(keymap.keys) == len(keys) == 46
    assert keys[MatrixPosition(3, 0)].x == 6
    assert keys[MatrixPosition(0, 6)].x == 8.5
    assert keys[MatrixPosition(3, 9)].x == 14.5
    assert keys[MatrixPosition(3, 5)].y > 3
    assert keymap.code(MatrixPosition(3, 0), 1) == "KEY_3_0"
    assert keymap.code(MatrixPosition(3, 9), 1) == "0x1000"


def test_import_rejects_incompatible_matrix(tmp_path):
    matrix = example_matrix()
    matrix[2][6] = "KC_A"
    path = tmp_path / "synthetic.vil"
    path.write_text(json.dumps({"layout": [matrix]}))
    with pytest.raises(ValueError, match="Unexpected physical position"):
        load_vial(path)
