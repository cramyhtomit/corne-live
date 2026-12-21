from corne_live.keymap.fixture import synthetic_keymap
from corne_live.keymap.model import Keymap, MatrixPosition
from corne_live.state.keypress import PressState, output_codes


def test_press_repeat_release_and_clear():
    state = PressState(synthetic_keymap())
    position = MatrixPosition(0, 1)
    state.event(0x10, True)
    state.event(0x10, True)
    assert state.highlights() == {position}
    state.event(0x10, False)
    assert not state.highlights()
    state.event(0x10, True)
    state.clear()
    assert not state.highlights()


def test_ambiguous_output_is_not_highlighted():
    original = synthetic_keymap()
    base = dict(original.layers[0])
    base[MatrixPosition(0, 2)] = "KC_Q"
    state = PressState(Keymap(original.keys, (base,)))
    state.event(0x10, True)
    assert not state.highlights()


def test_manual_layer_and_extended_scan_codes():
    state = PressState(synthetic_keymap(), layer=2)
    state.event(0x14B, True)
    assert state.highlights() == {MatrixPosition(1, 7)}
    state.event(0x14B, False)
    assert not state.highlights()


def test_supported_wrappers_and_unknown_actions():
    assert output_codes("LT2(KC_SPACE)") == {"SPACE"}
    assert output_codes("LSFT_T(KC_F)") == {"LSHIFT", "F"}
    assert output_codes("RCTL(KC_P)") == {"P"}
    assert output_codes("TD(25)") == set()
    assert output_codes("TG(6)") == set()
    assert output_codes("M0") == set()
