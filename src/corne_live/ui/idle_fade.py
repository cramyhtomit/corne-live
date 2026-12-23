"""Adjust compact overlay opacity during typing and idle periods."""

from time import monotonic

from PySide6.QtCore import QObject, QPropertyAnimation, QTimer


class IdleFade(QObject):
    def __init__(self, window: QObject, opacity: float, delay: float = 3.0,
                 duration: int = 250, typing_opacity: float = 0.2,
                 typing_delay: float = 1.5):
        super().__init__(window)
        self.window = window
        self.opacity = opacity
        self.typing_opacity = min(typing_opacity, opacity)
        self.typing_delay = typing_delay
        self.typing_started = None
        self.cooled = False
        self.active = False
        self.enabled = delay > 0
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(round(delay * 1000))
        self.timer.timeout.connect(self.fade_out)
        self.animation = QPropertyAnimation(window, b"windowOpacity", self)
        self.animation.setDuration(duration)

    def reconfigure(self, *, opacity: float, delay: float, duration: int,
                    typing_opacity: float, typing_delay: float, capturing: bool, held: bool):
        self.stop()
        self.opacity = opacity
        self.enabled = delay > 0
        self.timer.setInterval(round(delay * 1000))
        self.animation.setDuration(duration)
        self.typing_opacity = min(typing_opacity, opacity)
        self.typing_delay = typing_delay
        self.window.setProperty("windowOpacity", opacity)
        if capturing:
            self.start()
            self.activity(held)

    def start(self):
        if not self.enabled:
            return
        self.active = True
        self.typing_started = None
        self.cooled = False
        self.activity(held=False)

    def activity(self, held: bool):
        if not self.active:
            return
        if self.typing_started is None:
            self.animation.stop()
            self.window.setProperty("windowOpacity", self.opacity)
            if held:
                self.typing_started = monotonic()
        elif (held and not self.cooled and self.typing_delay > 0
              and self.typing_opacity < self.opacity
              and monotonic() - self.typing_started >= self.typing_delay):
            self.cooled = True
            self.animate_to(self.typing_opacity)
        if held:
            self.timer.stop()
        else:
            self.timer.start()

    def animate_to(self, opacity: float):
        self.animation.stop()
        self.animation.setStartValue(self.window.property("windowOpacity"))
        self.animation.setEndValue(opacity)
        self.animation.start()

    def fade_out(self):
        self.typing_started = None
        self.cooled = False
        self.animate_to(0.0)

    def stop(self):
        if not self.active:
            return
        self.active = False
        self.typing_started = None
        self.cooled = False
        self.timer.stop()
        self.animation.stop()
        self.window.setProperty("windowOpacity", self.opacity)
