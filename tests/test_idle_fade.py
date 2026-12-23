import pytest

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


def test_continuous_typing_dims_until_idle_then_restores(monkeypatch):
    app = QCoreApplication.instance() or QCoreApplication([])
    target = OpacityTarget()
    now = 0.0
    monkeypatch.setattr("corne_live.ui.idle_fade.monotonic", lambda: now)
    fade = IdleFade(target, 0.75, duration=20, typing_opacity=0.2, typing_delay=1.5)
    fade.timer.setInterval(80)
    fade.start()

    fade.activity(held=True)
    assert target.opacity == 0.75
    fade.activity(held=False)
    now = 1.0
    fade.activity(held=True)
    assert target.opacity == 0.75
    fade.activity(held=False)
    now = 1.6
    fade.activity(held=True)
    QTest.qWait(80)
    assert target.opacity == pytest.approx(0.2)

    # Further key events preserve the dimmed typing opacity.
    fade.activity(held=False)
    fade.activity(held=True)
    assert target.opacity == pytest.approx(0.2)
    QTest.qWait(120)
    assert target.opacity == pytest.approx(0.2)

    fade.activity(held=False)
    QTest.qWait(180)
    assert target.opacity == 0.0
    now = 5.0
    fade.activity(held=True)
    assert target.opacity == 0.75
    fade.stop()
    app.processEvents()


def test_typing_cooldown_can_be_disabled_and_never_increases_opacity(monkeypatch):
    app = QCoreApplication.instance() or QCoreApplication([])
    now = 0.0
    monkeypatch.setattr("corne_live.ui.idle_fade.monotonic", lambda: now)
    for opacity, typing_opacity, typing_delay in ((0.75, 0.2, 0), (0.15, 0.4, 1.5)):
        target = OpacityTarget()
        fade = IdleFade(target, opacity, duration=0, typing_opacity=typing_opacity,
                        typing_delay=typing_delay)
        fade.start()
        fade.activity(held=True)
        now += 2
        fade.activity(held=True)
        assert target.opacity == opacity
        fade.stop()
    app.processEvents()


def test_runtime_fade_disable_and_restore_while_held():
    app = QCoreApplication.instance() or QCoreApplication([])
    target = OpacityTarget()
    fade = IdleFade(target, 0.65)
    fade.start()
    fade.animate_to(0.2)
    fade.reconfigure(opacity=0.8, delay=0, duration=20, typing_opacity=0.2,
                     typing_delay=1.5, capturing=True, held=True)
    assert target.opacity == 0.8
    assert not fade.active
    assert not fade.timer.isActive()
    fade.reconfigure(opacity=0.8, delay=3, duration=20, typing_opacity=0.2,
                     typing_delay=1.5, capturing=True, held=True)
    assert fade.active
    assert not fade.timer.isActive()
    fade.activity(held=False)
    assert fade.timer.isActive()
    fade.stop()
    app.processEvents()
