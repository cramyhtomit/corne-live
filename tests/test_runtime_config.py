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


def test_help_describes_every_runtime_setting_and_reset():
    from corne_live.ui.runtime_config import SETTINGS, config_help

    help_text = config_help()
    for name in SETTINGS:
        assert f"--{name.replace('_', '-')}" in help_text
    assert "Reload saved runtime settings" in help_text
    assert "Examples:" in help_text


def test_reset_reads_current_file_and_validates_before_applying(tmp_path):
    from unittest.mock import Mock

    from corne_live.ui.runtime_config import RuntimeConfig, SETTINGS

    path = tmp_path / "config.toml"
    path.write_text('opacity = 0.7\nsize = 80\n')
    runtime = RuntimeConfig.__new__(RuntimeConfig)
    runtime.path = path
    runtime.preview = Mock()
    defaults = load_defaults()
    current = {name: defaults[name] for name in SETTINGS}
    current["monitor"] = 0
    runtime.settings = lambda: current
    runtime.preview.apply_runtime_setting.side_effect = current.__setitem__

    runtime.execute("--reset")
    assert current["opacity"] == 0.7
    assert current["size"] == 80
    path.write_text('opacity = 0.6\nsize = 90\n')
    runtime.execute("--reset")
    assert current["opacity"] == 0.6
    assert current["size"] == 90

    path.write_text('opacity = 0.2\nsize = 101\n')
    runtime.preview.apply_runtime_setting.reset_mock()
    with pytest.raises(ValueError, match="size"):
        runtime.execute("--reset")
    runtime.preview.apply_runtime_setting.assert_not_called()
    assert current["opacity"] == 0.6

    path.unlink()
    with pytest.raises(FileNotFoundError):
        runtime.execute("--reset")
    runtime.preview.apply_runtime_setting.assert_not_called()
