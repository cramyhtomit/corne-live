"""Fade the compact live overlay without hiding its input window."""

from PySide6.QtCore import QObject, QPropertyAnimation, QTimer


class IdleFade(QObject):
    def __init__(self, window: QObject, opacity: float, delay: float = 3.0, duration: int = 250):
        super().__init__(window)
        self.window = window
        self.opacity = opacity
        self.active = False
        self.enabled = delay > 0
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(round(delay * 1000))
        self.timer.timeout.connect(self.fade_out)
        self.animation = QPropertyAnimation(window, b"windowOpacity", self)
        self.animation.setDuration(duration)

    def start(self):
        if not self.enabled:
            return
        self.active = True
        self.activity(held=False)

    def activity(self, held: bool):
        if not self.active:
            return
        self.animation.stop()
        self.window.setProperty("windowOpacity", self.opacity)
        if held:
            self.timer.stop()
        else:
            self.timer.start()

    def fade_out(self):
        self.animation.setStartValue(self.window.property("windowOpacity"))
        self.animation.setEndValue(0.0)
        self.animation.start()

    def stop(self):
        if not self.active:
            return
        self.active = False
        self.timer.stop()
        self.animation.stop()
        self.window.setProperty("windowOpacity", self.opacity)
