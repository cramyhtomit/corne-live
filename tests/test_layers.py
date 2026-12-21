from corne_live.keymap.model import Keymap, MatrixPosition, PhysicalKey
from corne_live.state.layers import LayerInference


def example_keymap():
    a, b, c, d = (MatrixPosition(0, index) for index in range(4))
    keys = tuple(PhysicalKey(position, float(index), 0) for index, position in enumerate((a, b, c, d)))
    base = {a: "LT1(KC_SPACE)", b: "MO(2)", c: "TG(2)", d: "KC_A"}
    layer1 = {a: "KC_TRNS", b: "KC_TRNS", c: "KC_TRNS", d: "KC_B"}
    layer2 = dict.fromkeys(base, "KC_TRNS")
    return Keymap(keys, (base, layer1, layer2)), a, b, c, d


def test_layer_tap_hold_and_release():
    keymap, a, _, _, _ = example_keymap()
    state = LayerInference(keymap)
    assert state.observe(set(), 0) == {0}
    assert state.observe({a}, 1) == {0}
    assert state.observe({a}, 1.1) == {0}
    assert state.observe({a}, 1.21) == {0, 1}
    assert state.observe(set(), 1.3) == {0}
    assert state.observe({a}, 2) == {0}
    assert state.observe(set(), 2.05) == {0}


def test_toggle_and_stacked_transparency():
    keymap, a, b, c, d = example_keymap()
    state = LayerInference(keymap)
    state.observe(set(), 0)
    assert state.observe({a}, 1) == {0}
    assert state.observe({a, b}, 1.3) == {0, 1, 2}
    assert keymap.resolve(d, {0, 1, 2}) == "KC_B"
    assert state.observe({a}, 1.4) == {0, 1}
    assert state.observe({a, c}, 1.5) == {0, 1, 2}
    assert state.observe({a, c}, 1.6) == {0, 1, 2}
    assert state.observe(set(), 1.7) == {0, 2}
    assert state.observe({c}, 2) == {0}


def test_restart_requires_releasing_initially_held_keys():
    keymap, a, _, _, _ = example_keymap()
    state = LayerInference(keymap)
    assert state.observe({a}, 0) == {0}
    assert not state.ready
    assert state.observe({a}, 1) == {0}
    assert state.observe(set(), 2) == {0}
    assert state.ready
    state.reset(2)
    assert state.observe(set(), 3) == {0, 2}
