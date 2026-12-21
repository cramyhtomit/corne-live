from PySide6.QtCore import QCoreApplication, QObject, Property
from PySide6.QtTest import QTest

from corne_live.ui.idle_fade import IdleFade


class OpacityTarget(QObject):
    def __init__(self):
        super().__init__()
        self.opacity = 1.0

    def get_opacity(self):
        return self.opacity

    def set_opacity(self, value):
        self.opacity = value

    windowOpacity = Property(float, get_opacity, set_opacity)


def test_idle_fade_restores_on_press_and_waits_for_release():
    app = QCoreApplication.instance() or QCoreApplication([])
    target = OpacityTarget()
    fade = IdleFade(target, 0.65)
    assert fade.timer.interval() == 3000
    fade.timer.setInterval(30)
    fade.animation.setDuration(30)

    fade.start()
    QTest.qWait(120)
    assert target.opacity == 0.0

    fade.activity(held=True)
    assert target.opacity == 0.65
    QTest.qWait(120)
    assert target.opacity == 0.65

    fade.activity(held=False)
    QTest.qWait(120)
    assert target.opacity == 0.0

    fade.stop()
    assert target.opacity == 0.65
    QTest.qWait(120)
    assert target.opacity == 0.65
    app.processEvents()


def test_zero_idle_delay_disables_fade():
    app = QCoreApplication.instance() or QCoreApplication([])
    target = OpacityTarget()
    fade = IdleFade(target, 1.0, delay=0, duration=10)
    fade.start()
    assert not fade.active
    assert not fade.timer.isActive()
    app.processEvents()
