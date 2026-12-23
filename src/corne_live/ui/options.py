from dataclasses import dataclass


POSITIONS = ("top-left", "top-center", "top-right", "center", "bottom-left", "bottom-center", "bottom-right")


@dataclass(frozen=True)
class Options:
    configure: bool = False
    size: int = 50
    opacity: float = 0.85
    position: str = "bottom-center"
    monitor: int | None = None
    layer: int = 0
    mode: str = "preview"
    device: str | None = None
    stdout: bool = False
    fade: bool = True
    fade_after: float = 3.0
    fade_duration: int = 250
    typing_opacity: float = 0.2
    typing_delay: float = 1.5
    light_show: bool = False
    font_size: int = 80
    monitor_switch_key: str = "KC_LALT"

    @property
    def key_unit(self) -> int:
        return 58 if self.configure else round(58 * self.size / 100)
