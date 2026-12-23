"""Read explicit terminal commands and apply them on the Qt event thread."""

import argparse
from math import isfinite
import os
from queue import Empty, SimpleQueue
import sys
from threading import Thread

from PySide6.QtCore import QTimer

from corne_live.config import boolean, load_defaults, save_runtime_settings
from corne_live.state.double_tap import shortcut_code
from corne_live.ui.options import POSITIONS


SETTINGS = {
    "stdout": (boolean, "true or false", "Print status every five seconds and capture lifecycle messages."),
    "fade": (boolean, "true or false", "Enable automatic dimming during typing and fading after idle."),
    "fade_after": (float, "0–2147483 seconds", "Hide the overlay after this idle delay. Zero disables both opacity transitions."),
    "fade_duration": (int, "0–2147483647 milliseconds", "Duration of the dimming and fading animations."),
    "typing_delay": (float, "nonnegative seconds", "Time of continued typing before dimming. Zero disables typing dimming only."),
    "typing_opacity": (float, "0.1–1.0", "Window opacity during continued typing, capped at normal opacity."),
    "opacity": (float, "0.1–1.0", "Normal window opacity. 1.0 is fully opaque."),
    "size": (int, "50–100 percent", "Overall key and overlay dimensions."),
    "font_size": (int, "50–100 percent", "Key legend size, independently of the overlay size."),
    "monitor": (int, "0 for primary, or display number", "Move the overlay to the selected display."),
    "position": (str, ", ".join(POSITIONS), "Anchor the overlay within the selected display."),
    "monitor_switch_key": (str, 'basic keycode or "" to disable', "Double-tap this key to cycle displays."),
    "light_show": (boolean, "true or false", "Enable rainbow key colors while retaining labels and highlights."),
    "layer": (int, "manual or starting layer number", "Select the displayed layer or resynchronize the estimated starting layer."),
}


def config_help() -> str:
    parser = argparse.ArgumentParser(
        prog="Corne Live", add_help=False,
        usage="enter one command in the running terminal and press Enter",
        description="Change overlay settings immediately. Changes last until exit unless saved.",
        epilog=(
            "Examples:\n"
            "  --fade false      Keep the overlay at normal opacity.\n"
            "  --typing-delay 0  Keep idle fading and disable typing dimming.\n"
            "  --opacity 0.7     Set normal opacity to 70%.\n"
            "  --reset           Restore settings from the saved TOML file.\n"
            "\nMode, keymap, device and configuration window changes require a restart."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    commands = parser.add_argument_group("configuration commands")
    commands.add_argument("-h", "--help", "--config-help", action="store_true", help="Show this help.")
    commands.add_argument("--config-show", action="store_true", help="Display current live settings.")
    commands.add_argument("--config-save", action="store_true", help="Save current live settings to the selected TOML file.")
    commands.add_argument("--reset", action="store_true", help="Reload saved runtime settings from the selected TOML file.")
    settings = parser.add_argument_group("runtime settings")
    for name, (converter, accepted, description) in SETTINGS.items():
        metavar = "BOOL" if converter is boolean else "VALUE"
        settings.add_argument(f"--{name.replace('_', '-')}", metavar=metavar,
                              help=f"{description} ({accepted})")
    return parser.format_help()


def validate_setting(name, value):
    ranges = {"fade_after": (0, 2147483), "fade_duration": (0, 2147483647),
              "typing_delay": (0, float("inf")), "typing_opacity": (0.1, 1),
              "opacity": (0.1, 1), "size": (50, 100), "font_size": (50, 100),
              "monitor": (0, float("inf")), "layer": (0, float("inf"))}
    try:
        if name in ranges:
            low, high = ranges[name]
            if not low <= value <= high or (isinstance(value, float) and not isfinite(value)):
                raise ValueError
        if name == "position" and value not in POSITIONS:
            raise ValueError
        if name == "monitor_switch_key":
            shortcut_code(value)
    except ValueError:
        raise ValueError(f"--{name.replace('_', '-')}: expected {SETTINGS[name][1]}") from None


def parse_setting(command):
    flag, separator, value = command.replace("=", " ", 1).partition(" ")
    name = flag.removeprefix("--").replace("-", "_")
    if not flag.startswith("--") or name not in SETTINGS:
        raise ValueError("unknown command; use --config-help")
    converter, accepted, _ = SETTINGS[name]
    try:
        if not separator:
            raise ValueError
        value = value.strip()
        if name == "monitor_switch_key" and value in ('""', "''"):
            value = ""
        value = converter(value)
    except ValueError:
        raise ValueError(f"{flag}: expected {accepted}") from None
    validate_setting(name, value)
    return name, value


class RuntimeConfig:
    def __init__(self, preview, path):
        self.preview = preview
        self.path = path
        self.commands = SimpleQueue()
        self.timer = QTimer(preview)
        self.timer.timeout.connect(self.process)
        try:
            fd = sys.stdin.fileno()
        except (AttributeError, OSError, ValueError):
            return
        Thread(target=self.read, args=(fd,), daemon=True).start()
        self.timer.start(100)
        print("Live configuration available. Type --config-help and press Enter.", flush=True)

    def read(self, fd):
        # Read the console descriptor directly so a blocked daemon reader
        # cannot hold Python's buffered stdin lock at shutdown.
        pending = b""
        try:
            while chunk := os.read(fd, 4096):
                lines = (pending + chunk).split(b"\n")
                pending = lines.pop()
                for line in lines:
                    self.commands.put(line.decode("utf-8", errors="replace").strip())
            if pending:
                self.commands.put(pending.decode("utf-8", errors="replace").strip())
        except OSError:
            return

    def settings(self):
        values = {name: getattr(self.preview.options, name) for name in SETTINGS}
        values["monitor"] = values["monitor"] or 0
        values["light_show"] = self.preview.light_show
        values["layer"] = self.preview.layer.currentIndex()
        return values

    def process(self):
        for _ in range(20):
            try:
                command = self.commands.get_nowait()
            except Empty:
                return
            if not command:
                continue
            try:
                self.execute(command)
            except (ValueError, OSError) as error:
                print(f"Configuration error: {error}", flush=True)

    def execute(self, command):
        if command in ("--config-help", "--help", "-h"):
            print(config_help(), end="", flush=True)
        elif command == "--config-show":
            print("\n".join(f"{name} = {value}" for name, value in self.settings().items()), flush=True)
        elif command == "--reset":
            if self.path is None:
                raise ValueError("No configuration file selected")
            saved = load_defaults(self.path)
            values = {name: saved[name] for name in SETTINGS}
            values["monitor"] = values["monitor"] or 0
            # Validate all values before modifying the running overlay.
            for name, value in values.items():
                validate_setting(name, value)
                self.preview.validate_runtime_setting(name, value)
            current = self.settings()
            for name, value in values.items():
                if current[name] != value:
                    self.preview.apply_runtime_setting(name, value)
            print("Live settings restored from the saved configuration.", flush=True)
        elif command == "--config-save":
            if self.path is None:
                raise ValueError("No configuration file selected")
            save_runtime_settings(self.path, self.settings())
            print("Live settings saved.", flush=True)
        else:
            name, value = parse_setting(command)
            self.preview.apply_runtime_setting(name, value)
            print(f"{name} = {value}", flush=True)
