"""Load local TOML defaults for the command-line launcher."""

from dataclasses import asdict
import json
import tempfile
from pathlib import Path
import tomllib

from corne_live.ui.options import Options


CONFIG_TYPES = {
    "keymap": (str,),
    "mode": (str,),
    "device": (str, int),
    "size": (int,),
    "opacity": (float, int),
    "monitor": (int,),
    "monitor_switch_key": (str,),
    "position": (str,),
    "layer": (int,),
    "interactive": (bool,),
    "configure": (bool,),
    "stdout": (bool,),
    "fade": (bool,),
    "fade_after": (float, int),
    "fade_duration": (int,),
    "typing_opacity": (float, int),
    "typing_delay": (float, int),
    "light_show": (bool,),
    "font_size": (int,),
}


def boolean(value: str) -> bool:
    if value.lower() not in ("true", "false"):
        raise ValueError("expected true or false")
    return value.lower() == "true"


def load_defaults(path: Path | None = None) -> dict:
    defaults = {**asdict(Options()), "keymap": None}
    if path is None:
        return defaults
    with path.open("rb") as file:
        settings = tomllib.load(file)
    for name, value in settings.items():
        if name not in CONFIG_TYPES:
            raise ValueError(f"Unknown configuration setting: {name}")
        if type(value) not in CONFIG_TYPES[name]:
            raise ValueError(f"Invalid value type for configuration setting: {name}")
        # Accept the retired click-to-switch setting in existing config files.
        if name != "interactive":
            defaults[name] = value
    if "keymap" in settings:
        defaults["keymap"] = (path.parent / settings["keymap"]).resolve() if settings["keymap"] else None
    if "device" in settings:
        defaults["device"] = str(settings["device"]) if settings["device"] != "" else None
    if defaults["monitor"] == 0:
        defaults["monitor"] = None
    return defaults


def save_runtime_settings(path: Path, settings: dict) -> None:
    """Update flat TOML settings while retaining existing launch values."""
    existing = {}
    if path.exists():
        load_defaults(path)
        with path.open("rb") as file:
            existing = tomllib.load(file)
    existing.update(settings)
    content = "".join(f"{name} = {json.dumps(value, ensure_ascii=False)}\n"
                      for name, value in existing.items())
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(content)
            file.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
