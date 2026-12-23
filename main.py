import argparse
from pathlib import Path
import sys

from corne_live.config import boolean, load_defaults
from corne_live.state.double_tap import shortcut_code
from corne_live.ui.options import Options, POSITIONS
from corne_live.wsl import is_wsl, launch_windows


def main():
    parser = argparse.ArgumentParser(description="Show a Corne keyboard overlay.", argument_default=argparse.SUPPRESS)
    parser.add_argument("keymap", type=Path, nargs="?", default=None, help="Local Vial .vil export")
    parser.add_argument("--mode", choices=("preview", "input", "matrix"))
    parser.add_argument("--device", help="Keyboard number or USB VID:PID (matrix defaults to 55D4:0461)")
    parser.add_argument("--list-devices", "--list-keyboards", dest="list_keyboards",
                        action="store_true", default=False, help="List detected Windows keyboard interfaces and USB IDs, then exit")
    parser.add_argument("--size", type=int, help="Size as a percentage, 50–100 (default 50)")
    parser.add_argument("--font-size", type=int, help="Key label size as a percentage, 50–100 (default 80)")
    parser.add_argument("--opacity", type=float, help="Window opacity from 0.1 to 1.0")
    parser.add_argument("--monitor", type=int, help="Display number (default primary display)")
    parser.add_argument("--monitor-switch-key", help="Double-tap keycode to cycle monitors (default KC_LALT; empty disables)")
    parser.add_argument("--list-monitors", action="store_true", default=False, help="List display numbers and exit")
    parser.add_argument("--position", choices=POSITIONS)
    parser.add_argument("--layer", type=int, help="Manual or initial inferred layer")
    parser.add_argument("--interactive", action=argparse.BooleanOptionalAction, help=argparse.SUPPRESS)
    parser.add_argument("--configure", action=argparse.BooleanOptionalAction, help="Open the full configuration window")
    parser.add_argument("--stdout", nargs="?", const=True, type=boolean, help="Print routine terminal status messages (true or false)")
    parser.add_argument("--no-stdout", dest="stdout", action="store_false", help="Disable routine terminal status messages")
    parser.add_argument("--fade", action=argparse.BooleanOptionalAction, help="Enable automatic opacity transitions")
    parser.add_argument("--runtime-config", type=Path, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--fade-after", type=float, help="Idle seconds before fade (0 disables it)")
    parser.add_argument("--fade-duration", type=int, help="Fade animation duration in milliseconds")
    parser.add_argument("--typing-opacity", type=float, help="Opacity during sustained typing, 0.1–1.0 (default 0.2)")
    parser.add_argument("--typing-delay", type=float, help="Seconds of continuous typing before dimming (0 disables cooldown)")
    parser.add_argument("--light-show", action=argparse.BooleanOptionalAction, help="Show a spectrum of colors")
    config_group = parser.add_mutually_exclusive_group()
    config_group.add_argument("--config", type=Path, default=None, help="Alternative TOML defaults file")
    config_group.add_argument("--no-config", action="store_true", default=False, help="Ignore local TOML defaults")
    parser.add_argument("--parent-token", type=Path, default=None, help=argparse.SUPPRESS)
    args = parser.parse_args()
    config_path = args.config or Path(__file__).resolve().with_name("config.toml")
    args.runtime_config = args.runtime_config or config_path.resolve()
    if args.no_config or args.list_keyboards or args.list_monitors or (args.config is None and not config_path.exists()):
        config_path = None
    try:
        defaults = load_defaults(config_path)
    except (OSError, ValueError) as error:
        parser.error(f"Configuration: {error}")
    for name, value in defaults.items():
        if not hasattr(args, name) or (name == "keymap" and args.keymap is None):
            setattr(args, name, value)
    if args.mode not in ("preview", "input", "matrix"):
        parser.error("--mode must be preview, input or matrix.")
    if args.position not in POSITIONS:
        parser.error("--position must be a recognized screen anchor.")
    if not 0 <= args.fade_after <= 2147483:
        parser.error("--fade-after must be a nonnegative number of seconds within the timer range.")
    if not 0 <= args.fade_duration <= 2147483647:
        parser.error("--fade-duration must be a nonnegative number of milliseconds within the timer range.")
    if not 0.1 <= args.typing_opacity <= 1:
        parser.error("--typing-opacity must be between 0.1 and 1.0.")
    if not 0 <= args.typing_delay < float("inf"):
        parser.error("--typing-delay must be a nonnegative finite number of seconds.")
    if not 50 <= args.size <= 100:
        parser.error("--size must be between 50 and 100.")
    if not 50 <= args.font_size <= 100:
        parser.error("--font-size must be between 50 and 100.")
    if args.monitor is not None and args.monitor < 1:
        parser.error("--monitor must be a positive display number.")
    try:
        shortcut_code(args.monitor_switch_key)
    except ValueError as error:
        parser.error(str(error))
    if is_wsl():
        return launch_windows(args, Path(__file__).resolve())
    if args.list_monitors:
        from PySide6.QtWidgets import QApplication
        app = QApplication([])
        for index, screen in enumerate(app.screens(), start=1):
            geometry = screen.geometry()
            primary = " (primary)" if screen == app.primaryScreen() else ""
            print(f"Monitor {index}: {screen.name()} - {geometry.width()}x{geometry.height()}{primary}")
        return 0
    if args.list_keyboards:
        if sys.platform != "win32":
            parser.error("Keyboard discovery requires Windows Python.")
        from corne_live.devices.windows import RawInput
        devices = RawInput().devices()
        if not devices:
            print("No Windows keyboard interfaces detected.")
        for device in devices:
            print(device.label)
        return 0
    if not 0.1 <= args.opacity <= 1:
        parser.error("--opacity must be between 0.1 and 1.0.")
    if args.mode == "input" and not args.device:
        parser.error("--mode input requires --device (see --list-devices).")
    if args.mode == "matrix" and args.keymap is None:
        parser.error("--mode matrix requires a local Vial export.")
    from corne_live.ui.preview import run
    return run(args.keymap, Options(
        configure=args.configure, size=args.size, opacity=args.opacity, font_size=args.font_size,
        position=args.position, monitor=args.monitor, layer=args.layer, mode=args.mode,
        monitor_switch_key=args.monitor_switch_key,
        device=args.device,
        stdout=args.stdout, fade=args.fade, fade_after=args.fade_after, fade_duration=args.fade_duration, light_show=args.light_show,
        typing_opacity=args.typing_opacity, typing_delay=args.typing_delay,
    ), parent_token=args.parent_token, config_path=args.runtime_config)


if __name__ == "__main__":
    raise SystemExit(main())
