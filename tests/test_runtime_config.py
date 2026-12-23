import pytest

from corne_live.config import load_defaults, save_runtime_settings
from corne_live.ui.runtime_config import parse_setting


@pytest.mark.parametrize(("command", "expected"), [
    ("--stdout true", ("stdout", True)),
    ("--stdout false", ("stdout", False)),
    ("--fade false", ("fade", False)),
    ("--fade true", ("fade", True)),
    ("--typing-delay=0", ("typing_delay", 0.0)),
    ("--size 80", ("size", 80)),
    ('--monitor-switch-key ""', ("monitor_switch_key", "")),
])
def test_runtime_commands(command, expected):
    assert parse_setting(command) == expected


@pytest.mark.parametrize("command", [
    "--fade maybe", "--size 101", "--opacity nan", "--typing-delay inf",
    "--monitor -1", "--mode matrix", "--position somewhere", "--opacity",
])
def test_runtime_commands_reject_invalid_values(command):
    with pytest.raises(ValueError):
        parse_setting(command)


def test_save_preserves_launch_settings(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text('keymap = "keymaps/test.vil"\nmode = "matrix"\nfade_after = 5.0\n')
    save_runtime_settings(path, {"fade": False, "size": 80, "opacity": 0.6})
    values = load_defaults(path)
    assert values["keymap"] == tmp_path / "keymaps/test.vil"
    assert values["mode"] == "matrix"
    assert values["fade_after"] == 5.0
    assert values["fade"] is False
    assert values["size"] == 80
    assert values["opacity"] == 0.6
