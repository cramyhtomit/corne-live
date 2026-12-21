from corne_live.ui.options import Options


def test_overlay_size_uses_original_key_unit_as_100_percent():
    assert Options().key_unit == 29
    assert Options(size=75).key_unit == 44
    assert Options(size=100).key_unit == 58
    assert Options(configure=True).key_unit == 58
