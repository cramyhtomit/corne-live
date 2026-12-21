import pytest

from corne_live.state.double_tap import DoubleTap, shortcut_code


def test_two_short_taps_trigger_once_despite_repeated_reports():
    tap = DoubleTap()
    assert not tap.observe({0x38}, True, 0.0)
    assert not tap.observe({0x38}, True, 0.02)
    assert not tap.observe(set(), True, 0.05)
    assert not tap.observe({0x38}, True, 0.15)
    assert tap.observe(set(), True, 0.20)
    assert not tap.observe(set(), True, 0.21)
    assert not tap.observe({0x38}, True, 0.25)
    assert not tap.observe(set(), True, 0.30)


@pytest.mark.parametrize("interruption", ["chord", "other key", "long hold", "timeout", "reset"])
def test_interrupted_taps_do_not_trigger(interruption):
    tap = DoubleTap()
    tap.observe({0x38}, True, 0.0)
    tap.observe(set(), True, 0.05)
    if interruption == "chord":
        tap.observe({0x38, 0x0F}, False, 0.10)
        tap.observe(set(), False, 0.15)
    elif interruption == "other key":
        tap.observe({0x0F}, False, 0.10)
        tap.observe(set(), False, 0.15)
    elif interruption == "long hold":
        tap.observe({0x38}, True, 0.10)
        assert not tap.observe(set(), True, 0.40)
    elif interruption == "reset":
        tap.reset()
    now = {"timeout": 0.6, "long hold": 0.42}.get(interruption, 0.20)
    assert not tap.observe({0x38}, True, now)
    assert not tap.observe(set(), True, now + 0.05)


def test_shortcut_code_accepts_basic_keys_and_disabled_setting():
    assert shortcut_code("KC_LALT") == "LALT"
    assert shortcut_code("KC_RCTL") == "RCTRL"
    assert shortcut_code("") == ""
    with pytest.raises(ValueError):
        shortcut_code("MO(1)")
