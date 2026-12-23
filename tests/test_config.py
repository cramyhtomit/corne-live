from pathlib import Path
import runpy
import sys

import pytest

from corne_live.config import load_defaults
from corne_live.ui.options import Options


def test_config_loads_local_path_and_all_overlay_defaults(tmp_path):
    path = tmp_path / "custom.toml"
    path.write_text('keymap = "keymaps/test.vil"\nmode = "matrix"\nmonitor = 2\nsize = 75\n'
                    'opacity = 0.65\nfade_after = 5.5\nfade_duration = 600\ninteractive = true\nlight_show = true\nfont_size = 70\ntyping_opacity = 0.4\ntyping_delay = 2.0\n')
    values = load_defaults(path)
    assert values["keymap"] == tmp_path / "keymaps" / "test.vil"
    assert values["mode"] == "matrix"
    assert values["monitor"] == 2
    assert values["monitor_switch_key"] == "KC_LALT"
    assert values["size"] == 75
    assert values["opacity"] == 0.65
    assert values["fade_after"] == 5.5
    assert values["fade_duration"] == 600
    assert "interactive" not in values
    assert values["light_show"] is True
    assert values["font_size"] == 70
    assert values["typing_opacity"] == 0.4
    assert values["typing_delay"] == 2.0
    assert values["layer"] == Options().layer


def test_config_rejects_unknown_and_incompatible_values(tmp_path):
    path = tmp_path / "invalid.toml"
    path.write_text('fade_after = "three"')
    with pytest.raises(ValueError, match="fade_after"):
        load_defaults(path)
    path.write_text('extra = 3')
    with pytest.raises(ValueError, match="Unknown configuration setting"):
        load_defaults(path)


def test_cli_overrides_config_and_can_disable_it(tmp_path, monkeypatch):
    script = Path(__file__).resolve().parents[1] / "main.py"
    main = runpy.run_path(str(script))["main"]
    config = tmp_path / "custom.toml"
    config.write_text('keymap = "example.vil"\nmode = "matrix"\nsize = 75\ninteractive = true\nfade_after = 7\nfont_size = 70\ntyping_opacity = 0.4\ntyping_delay = 2.0\nstdout = true\n')
    captured = {}
    monkeypatch.setitem(main.__globals__, "is_wsl", lambda: True)
    monkeypatch.setitem(main.__globals__, "launch_windows", lambda args, script: captured.update(vars(args)) or 0)
    monkeypatch.setattr(sys, "argv", [str(script), "--config", str(config), "--size", "100", "--font-size", "90", "--fade-after", "0", "--no-interactive"])
    assert main() == 0
    assert captured["keymap"] == tmp_path / "example.vil"
    assert captured["mode"] == "matrix"
    assert captured["size"] == 100
    assert captured["fade_after"] == 0
    assert captured["font_size"] == 90
    assert captured["typing_opacity"] == 0.4
    assert captured["typing_delay"] == 2.0
    assert captured["stdout"] is True
    for flag in (["--stdout", "false"], ["--no-stdout"]):
        monkeypatch.setattr(sys, "argv", [str(script), "--config", str(config), *flag])
        assert main() == 0
        assert captured["stdout"] is False
    monkeypatch.setattr(sys, "argv", [str(script), "--no-config"])
    assert main() == 0
    assert captured["keymap"] is None
    assert captured["mode"] == "preview"
    assert captured["size"] == 50
    assert captured["fade_after"] == 3.0
    assert captured["font_size"] == 80
    assert captured["typing_opacity"] == 0.2
    assert captured["typing_delay"] == 1.5
    assert captured["stdout"] is False
    monkeypatch.setattr(sys, "argv", [str(script), "--no-config", "--stdout", "true"])
    assert main() == 0
    assert captured["stdout"] is True
