"""Launch the native Windows application from a WSL checkout."""

from argparse import Namespace
import os
from pathlib import Path, PureWindowsPath
import subprocess
import sys
import tempfile


def is_wsl() -> bool:
    if sys.platform != "linux":
        return False
    try:
        return "microsoft" in Path("/proc/sys/kernel/osrelease").read_text().lower()
    except OSError:
        return False


def windows_path(path: Path) -> str:
    return subprocess.check_output(["wslpath", "-w", str(path.resolve())], text=True).strip()


def launch_windows(args: Namespace, script: Path) -> int:
    try:
        local_app_data = subprocess.check_output(
            ["powershell.exe", "-NoProfile", "-Command", '[Environment]::GetFolderPath("LocalApplicationData")'],
            text=True,
        ).strip()
        if not local_app_data:
            raise ValueError("Windows LocalApplicationData could not be resolved.")
        env = os.environ.copy()
        env["UV_PROJECT_ENVIRONMENT"] = str(PureWindowsPath(local_app_data) / "CorneLive" / "venv")
        inherited = env.get("WSLENV", "").split(":")
        inherited = [entry for entry in inherited if entry and entry.split("/")[0] != "UV_PROJECT_ENVIRONMENT"]
        env["WSLENV"] = ":".join([*inherited, "UV_PROJECT_ENVIRONMENT/w"])
        command = ["uv.exe", "run", "--project", windows_path(script.parent), "python", windows_path(script)]
        if args.keymap is not None:
            command.append(windows_path(args.keymap))
        command.extend([
            "--mode", args.mode, "--size", str(args.size), "--opacity", str(args.opacity),
            "--position", args.position, "--layer", str(args.layer),
            "--fade-after", str(args.fade_after), "--fade-duration", str(args.fade_duration),
            "--font-size", str(args.font_size),
            "--typing-opacity", str(args.typing_opacity), "--typing-delay", str(args.typing_delay),
            "--monitor-switch-key", args.monitor_switch_key,
            "--no-config",
        ])
        if args.stdout:
            command.append("--stdout")
        if not getattr(args, "fade", True):
            command.append("--no-fade")
        if getattr(args, "runtime_config", None) is not None:
            command.extend(["--runtime-config", windows_path(args.runtime_config)])
        if args.device is not None:
            command.extend(["--device", args.device])
        if args.monitor is not None:
            command.extend(["--monitor", str(args.monitor)])
        for enabled, flag in ((args.list_keyboards, "--list-keyboards"), (args.list_monitors, "--list-monitors"),
                              (args.configure, "--configure"),
                              (args.light_show, "--light-show")):
            if enabled:
                command.append(flag)
        # The Windows overlay watches this token, so Ctrl+C on the Linux
        # terminal can shut it down even when Windows misses the console signal.
        with tempfile.TemporaryDirectory(prefix="corne-live-") as directory:
            token = Path(directory) / "running"
            token.touch()
            command.extend(["--parent-token", windows_path(token)])
            process = subprocess.Popen(command, env=env)
            try:
                return process.wait()
            except KeyboardInterrupt:
                token.unlink(missing_ok=True)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    process.wait()
                except KeyboardInterrupt:
                    pass
                return 130
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Could not launch Windows Corne Live: {error}", file=sys.stderr)
        print("Install Windows uv and enable WSL interoperability, or run from native Windows.", file=sys.stderr)
        return 1
