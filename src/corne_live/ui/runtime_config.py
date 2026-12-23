"""Read explicit terminal commands and apply them on the Qt event thread."""

from math import isfinite
import os
from queue import Empty, SimpleQueue
import sys
from threading import Thread

from PySide6.QtCore import QTimer

from corne_live.config import save_runtime_settings
from corne_live.state.double_tap import shortcut_code
from corne_live.ui.options import POSITIONS


def boolean(value):
    if value.lower() not in ("true", "false"):
        raise ValueError("expected true or false")
    return value.lower() == "true"


SETTINGS = {
    "fade": (boolean, "true or false"),
    "fade_after": (float, "0–2147483 seconds"),
    "fade_duration": (int, "0–2147483647 milliseconds"),
    "typing_delay": (float, "nonnegative seconds"),
    "typing_opacity": (float, "0.1–1.0"),
    "opacity": (float, "0.1–1.0"),
    "size": (int, "50–100"),
    "font_size": (int, "50–100"),
    "monitor": (int, "0 for primary, or display number"),
    "position": (str, ", ".join(POSITIONS)),
    "monitor_switch_key": (str, 'basic keycode or "" to disable'),
    "light_show": (boolean, "true or false"),
    "layer": (int, "manual or starting layer number"),
}


def parse_setting(command):
    flag, separator, value = command.replace("=", " ", 1).partition(" ")
    name = flag.removeprefix("--").replace("-", "_")
    if not flag.startswith("--") or name not in SETTINGS:
        raise ValueError("unknown command; use --config-help")
    converter, description = SETTINGS[name]
    try:
        if not separator:
            raise ValueError
        value = value.strip()
        if name == "monitor_switch_key" and value in ('""', "''"):
            value = ""
        value = converter(value)
        ranges = {"fade_after": (0, 2147483), "fade_duration": (0, 2147483647),
                  "typing_delay": (0, float("inf")), "typing_opacity": (0.1, 1),
                  "opacity": (0.1, 1), "size": (50, 100), "font_size": (50, 100),
                  "monitor": (0, float("inf")), "layer": (0, float("inf"))}
        if name in ranges:
            low, high = ranges[name]
            if not low <= value <= high or (isinstance(value, float) and not isfinite(value)):
                raise ValueError
        if name == "position" and value not in POSITIONS:
            raise ValueError
        if name == "monitor_switch_key":
            shortcut_code(value)
    except ValueError:
        raise ValueError(f"{flag}: expected {description}") from None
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
        if command == "--config-help":
            print("Live commands:\n" + "\n".join(
                f"  --{name.replace('_', '-')} {description}"
                for name, (_, description) in SETTINGS.items()
            ) + "\n  --config-show\n  --config-save", flush=True)
        elif command == "--config-show":
            print("\n".join(f"{name} = {value}" for name, value in self.settings().items()), flush=True)
        elif command == "--config-save":
            if self.path is None:
                raise ValueError("No configuration file selected")
            save_runtime_settings(self.path, self.settings())
            print("Live settings saved.", flush=True)
        else:
            name, value = parse_setting(command)
            self.preview.apply_runtime_setting(name, value)
            print(f"{name} = {value}", flush=True)
