import argparse
from pathlib import Path
import sys

from corne_live.ui.options import Options, POSITIONS
from corne_live.wsl import is_wsl, launch_windows


def main():
    parser = argparse.ArgumentParser(description="Show a Corne keyboard overlay.")
    parser.add_argument("keymap", type=Path, nargs="?", help="Local Vial .vil export")
    parser.add_argument("--mode", choices=("preview", "input", "matrix"), default="preview")
    parser.add_argument("--device", help="Keyboard number or USB VID:PID (matrix defaults to 55D4:0461)")
    parser.add_argument("--list-keyboards", action="store_true", help="List Windows keyboard interfaces and exit")
    parser.add_argument("--size", type=int, default=50, help="Size as a percentage, 50–100 (default 50)")
    parser.add_argument("--opacity", type=float, default=0.85, help="Window opacity from 0.1 to 1.0")
    parser.add_argument("--position", choices=POSITIONS, default="bottom-center")
    parser.add_argument("--layer", type=int, default=0, help="Manual or initial inferred layer")
    parser.add_argument("--interactive", action="store_true", help="Allow mouse interaction with the overlay")
    parser.add_argument("--configure", action="store_true", help="Open the full configuration window")
    parser.add_argument("--parent-token", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not 50 <= args.size <= 100:
        parser.error("--size must be between 50 and 100.")
    if is_wsl():
        return launch_windows(args, Path(__file__).resolve())
    if args.list_keyboards:
        if sys.platform != "win32":
            parser.error("Keyboard discovery requires Windows Python.")
        from corne_live.devices.windows import RawInput
        for device in RawInput().devices():
            print(device.label)
        return 0
    if not 0.1 <= args.opacity <= 1:
        parser.error("--opacity must be between 0.1 and 1.0.")
    if args.mode == "input" and not args.device:
        parser.error("--mode input requires --device (see --list-keyboards).")
    if args.mode == "matrix" and args.keymap is None:
        parser.error("--mode matrix requires a local Vial export.")
    from corne_live.ui.preview import run
    return run(args.keymap, Options(
        configure=args.configure, size=args.size, opacity=args.opacity,
        position=args.position, layer=args.layer, mode=args.mode,
        device=args.device, interactive=args.interactive,
    ), parent_token=args.parent_token)


if __name__ == "__main__":
    raise SystemExit(main())
