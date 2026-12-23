from argparse import Namespace
from pathlib import Path, PurePosixPath

from corne_live import wsl


def launcher_args():
    return Namespace(keymap=PurePosixPath("keymaps/my layout.vil"), mode="matrix", size=100,
                     opacity=0.65, position="bottom-right", layer=2, device=None,
                     list_keyboards=False, list_monitors=False, monitor=2, configure=False,
                     fade_after=3.0, fade_duration=250, light_show=True, font_size=75, typing_opacity=0.4, typing_delay=2.0,
                     monitor_switch_key="KC_LALT", stdout=True)


def test_windows_launcher_forwards_options_and_uses_separate_environment(monkeypatch):
    monkeypatch.setenv("WSLENV", "EXAMPLE/w:UV_PROJECT_ENVIRONMENT/p")
    monkeypatch.setattr(wsl.subprocess, "check_output", lambda *a, **kw: r"C:\Users\Example\AppData\Local")
    monkeypatch.setattr(wsl, "windows_path", lambda path: f"WINDOWS:{path}")
    captured = {}

    class Process:
        def __init__(self, command, env):
            captured.update(command=command, env=env)
            captured["token"] = Path(command[-1].removeprefix("WINDOWS:"))
            assert captured["token"].exists()

        def wait(self):
            return 0

    monkeypatch.setattr(wsl.subprocess, "Popen", Process)
    assert wsl.launch_windows(launcher_args(), PurePosixPath("/project/main.py")) == 0
    assert captured["command"][:-2] == [
        "uv.exe", "run", "--project", "WINDOWS:/project", "python", "WINDOWS:/project/main.py",
        "WINDOWS:keymaps/my layout.vil", "--mode", "matrix", "--size", "100", "--opacity", "0.65",
        "--position", "bottom-right", "--layer", "2", "--fade-after", "3.0", "--fade-duration", "250",
        "--font-size", "75", "--typing-opacity", "0.4", "--typing-delay", "2.0", "--monitor-switch-key", "KC_LALT", "--no-config", "--stdout", "--monitor", "2", "--light-show",
    ]
    assert captured["command"][-2] == "--parent-token"
    assert not captured["token"].exists()
    assert captured["env"]["WSLENV"] == "EXAMPLE/w:UV_PROJECT_ENVIRONMENT/w"
    assert captured["env"]["UV_PROJECT_ENVIRONMENT"] == r"C:\Users\Example\AppData\Local\CorneLive\venv"


def test_ctrl_c_removes_parent_token_before_waiting_for_windows(monkeypatch):
    monkeypatch.setattr(wsl.subprocess, "check_output", lambda *a, **kw: r"C:\Example")
    monkeypatch.setattr(wsl, "windows_path", str)

    class Process:
        def __init__(self, command, env):
            self.token = Path(command[-1])

        def wait(self, timeout=None):
            if timeout is None:
                assert self.token.exists()
                raise KeyboardInterrupt
            assert not self.token.exists()
            return 130

    monkeypatch.setattr(wsl.subprocess, "Popen", Process)
    assert wsl.launch_windows(launcher_args(), PurePosixPath("/project/main.py")) == 130
