from dataclasses import replace
from pathlib import Path
import logging
import sys
import signal
from time import monotonic

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon, QPainter, QColor, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton,
    QSlider, QVBoxLayout, QWidget, QMessageBox, QSystemTrayIcon, QMenu, QGraphicsDropShadowEffect,
)

from corne_live.state.keypress import PressState, SCAN_CODES, output_codes
from corne_live.state.double_tap import DoubleTap, shortcut_code
from corne_live.state.layers import LayerInference
from corne_live.devices.vial_matrix import VialMatrix
from corne_live.keymap.fixture import synthetic_keymap
from corne_live.keymap.model import Keymap
from corne_live.keymap.vial import load_vial
from corne_live.ui.options import Options
from corne_live.ui.idle_fade import IdleFade
from corne_live.ui.runtime_config import RuntimeConfig
from corne_live.ui.key_colors import key_color, key_style, spectrum_color

logger = logging.getLogger(__name__)


class Preview(QWidget):
    def __init__(self, keymap: Keymap | None = None, options: Options | None = None):
        super().__init__()
        self.options = options if options is not None else Options(configure=True)
        self.monitor_switch_code = shortcut_code(self.options.monitor_switch_key)
        self.monitor_tap = DoubleTap()
        self.tray = None
        self.badge = None
        self.light_show = self.options.light_show
        self.key_glows = {}
        self.idle_fade = None if self.options.configure else IdleFade(
            self, self.options.opacity, self.options.fade_after if self.options.fade else 0, self.options.fade_duration,
            typing_opacity=self.options.typing_opacity, typing_delay=self.options.typing_delay,
        )
        self.requested_device_path = None
        self.keymap = keymap if keymap is not None else synthetic_keymap()
        if not 0 <= self.options.layer < len(self.keymap.layers):
            raise ValueError(f"Layer {self.options.layer} is outside this keymap.")
        self.state = PressState(self.keymap)
        self.raw = None
        self.matrix = None
        self.inference = LayerInference(self.keymap)
        self.inferred_layers = None
        self.matrix_timer = QTimer(self)
        self.matrix_timer.setInterval(25)
        self.matrix_timer.timeout.connect(self.poll_matrix)
        self.next_unlock_check = 0.0
        if sys.platform == "win32":
            from corne_live.devices.windows import RawInput
            self.raw = RawInput()
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle("Corne Live · Preview")
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        self.setStyleSheet("""
            QWidget { background: #161e25; color: #dfe9ec; font-size: 13px; }
            QPushButton, QComboBox { background: #263740; border: 1px solid #425760;
                border-radius: 6px; padding: 6px 12px; }
            QPushButton:hover { background: #344c55; }
            QLabel#status { color: #9ab2b9; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 14)
        header = QHBoxLayout()
        title = QLabel("CORNE LIVE")
        title.setStyleSheet("font-weight: 700; letter-spacing: 1px; color: #85e2bd;")
        header.addWidget(title)
        header.addStretch()
        self.layer = QComboBox()
        self.layer.addItems(
            [f"Layer {index}" for index in range(len(self.keymap.layers))]
            if keymap is not None else ["0 · Base", "1 · Numbers", "2 · Navigation"]
        )
        header.addWidget(self.layer)
        close = QPushButton("Exit")
        close.clicked.connect(self.close)
        header.addWidget(close)
        root.addLayout(header)
        source = "Imported Vial layout" if keymap is not None else "Synthetic layout"
        self.status = QLabel(f"{source} · Manual layer selection (base fallback)")
        self.status.setObjectName("status")
        root.addWidget(self.status)
        if self.raw is not None:
            input_controls = QHBoxLayout()
            self.devices = QComboBox()
            input_controls.addWidget(self.devices, 1)
            self.refresh = QPushButton("Refresh keyboards")
            self.refresh.clicked.connect(self.refresh_devices)
            input_controls.addWidget(self.refresh)
            self.capture = QPushButton("Start input")
            self.capture.clicked.connect(self.toggle_capture)
            input_controls.addWidget(self.capture)
            self.matrix_button = QPushButton("Start matrix")
            self.matrix_button.setEnabled(keymap is not None)
            self.matrix_button.clicked.connect(self.toggle_matrix)
            input_controls.addWidget(self.matrix_button)
            root.addLayout(input_controls)
            self.refresh_devices()
        self.board = QFrame()
        unit = self.options.key_unit
        width = round((max(key.x for key in self.keymap.keys) + 1) * unit)
        height = round((max(key.y for key in self.keymap.keys) + 1) * unit)
        padding = max(5, unit // 5)
        self.board.setFixedSize(width + 2 * padding, height + 2 * padding)
        self.board.setStyleSheet("QFrame { background: transparent; }")
        self.buttons = {}
        for key in self.keymap.keys:
            button = QPushButton(self.board)
            button.setProperty("keycap", True)
            button.setGeometry(padding + round(key.x * unit), padding + round(key.y * unit), unit - max(2, unit // 12), unit - max(2, unit // 12))
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            glow = QGraphicsDropShadowEffect(button)
            glow.setOffset(0, 0)
            glow.setBlurRadius(max(8, unit // 2))
            glow.setEnabled(False)
            button.setGraphicsEffect(glow)
            self.key_glows[key.position] = glow
            self.buttons[key.position] = button
        root.addWidget(self.board)
        controls = QHBoxLayout()
        controls.addWidget(QLabel("Opacity"))
        opacity = QSlider(Qt.Orientation.Horizontal)
        opacity.setRange(10, 100)
        opacity.setValue(round(self.options.opacity * 100))
        opacity.valueChanged.connect(lambda value: self.setWindowOpacity(value / 100))
        controls.addWidget(opacity)
        self.pause = QPushButton("Pause preview")
        self.pause.setCheckable(True)
        self.pause.toggled.connect(self.set_paused)
        controls.addWidget(self.pause)
        light_show = QPushButton("Light show")
        light_show.setCheckable(True)
        light_show.setChecked(self.light_show)
        light_show.toggled.connect(self.set_light_show)
        controls.addWidget(light_show)
        root.addLayout(controls)
        self.layer.currentIndexChanged.connect(self.update_labels)
        self.layer.setCurrentIndex(self.options.layer)
        self.update_labels(self.options.layer)
        self.setWindowOpacity(self.options.opacity)
        if not self.options.configure:
            self.make_overlay(root, unit)
        self.setFixedSize(self.sizeHint())

    def make_overlay(self, root, unit: int):
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool |
                            Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus |
                            Qt.WindowType.WindowTransparentForInput)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        for child in self.findChildren(QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly):
            if child is not self.board:
                child.hide()
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.set_overlay_style(unit)
        self.badge = QLabel()
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.badge.setFixedWidth(round(2.8 * unit))
        root.insertWidget(0, self.badge, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.set_status(self.status.text())
        self.create_tray()
        if sys.platform == "win32":
            self.last_foreground_window = None
            self.foreground_timer = QTimer(self)
            self.foreground_timer.setInterval(250)
            self.foreground_timer.timeout.connect(self.check_foreground_window)
            self.foreground_timer.start()

    def set_overlay_style(self, unit):
        font_size = round(7 + (unit - 29) * 5 / 29)
        self.setStyleSheet(f"""
            QWidget {{ background: transparent; color: #eaf9f6; }}
            QMenu {{ background: #1b282e; color: #eaf9f6; border: 1px solid #48616a; }}
            QMenu::item {{ padding: 5px 20px; }}
            QMenu::item:selected {{ background: #36534f; }}
            QLabel {{ color: #eaf9f6; background: rgba(20, 32, 39, 170);
                border-radius: 3px; font-size: {font_size}px; padding: 1px; }}
        """)

    def create_tray(self):
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("#85e2bd"))
        painter.setPen(Qt.PenStyle.NoPen)
        for x in (2, 11, 21):
            for y in (7, 16):
                painter.drawRoundedRect(x, y, 8, 8, 2, 2)
        painter.end()
        self.tray = QSystemTrayIcon(QIcon(pixmap), self)
        menu = QMenu(self)
        self.tray_pause = menu.addAction("Pause")
        self.tray_pause.triggered.connect(lambda: self.pause.setChecked(not self.pause.isChecked()))
        resync = menu.addMenu("Starting layer")
        for index in range(len(self.keymap.layers)):
            resync.addAction(f"Layer {index}", lambda checked=False, index=index: self.resync_layer(index))
        light_show = self.tray_light_show = menu.addAction("Light show")
        light_show.setCheckable(True)
        light_show.setChecked(self.light_show)
        light_show.toggled.connect(self.set_light_show)
        menu.addSeparator()
        menu.addAction("Exit", self.close)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip(self.status.text())
        self.tray.show()

    def set_status(self, message: str):
        self.status.setText(message)
        if self.badge is not None:
            if self.pause.isChecked():
                text = "Paused"
            elif self.matrix is not None:
                text = f"L{max(self.inferred_layers or {0})} · est" if self.inference.ready else "Release keys"
            elif self.options.mode != "preview" and (self.raw is None or self.raw.selected is None):
                text = "Offline"
            else:
                text = f"L{self.layer.currentIndex()} · manual"
            self.badge.setText(text)
            if self.tray is not None:
                self.tray.setToolTip(message)

    def resync_layer(self, layer: int):
        if self.layer.currentIndex() == layer:
            self.update_labels(layer)
        else:
            self.layer.setCurrentIndex(layer)
        self.set_status(self.status.text())

    def place_overlay(self):
        app = QApplication.instance()
        display = app.primaryScreen() if self.options.monitor is None else app.screens()[self.options.monitor - 1]
        self.winId()
        self.windowHandle().setScreen(display)
        self.move_overlay(display)

    def log_status(self):
        if not self.options.stdout:
            return
        if self.pause.isChecked():
            capture = "paused"
        elif self.matrix is not None:
            capture = "matrix active"
        elif self.raw is not None and self.raw.selected is not None:
            capture = "raw input active"
        elif self.options.mode == "preview":
            capture = "preview"
        else:
            capture = "offline"
        opacity = self.windowOpacity()
        if not self.isVisible() or self.isMinimized():
            visibility = "hidden"
        elif opacity == 0:
            visibility = "transparent"
        else:
            visibility = "shown by Qt"
        screens = QApplication.screens()
        screen = self.screen()
        monitor = screens.index(screen) + 1 if screen in screens else "unknown"
        logger.info("Running | %s | overlay %s | opacity %.0f%% | monitor %s",
                    capture, visibility, opacity * 100, monitor)

    def restore_overlay_topmost(self):
        if (sys.platform == "win32" and not self.options.configure and self.isVisible()
                and self.windowOpacity() > 0):
            from corne_live.ui.windows import restore_topmost
            if not restore_topmost(int(self.winId())):
                logger.warning("Could not restore overlay window's topmost position")

    def check_foreground_window(self):
        from corne_live.ui.windows import foreground_window
        current = foreground_window()
        if current != self.last_foreground_window:
            self.last_foreground_window = current
            self.restore_overlay_topmost()

    def next_monitor(self):
        screens = QApplication.screens()
        if len(screens) < 2:
            return
        current = self.screen()
        index = screens.index(current) if current in screens else -1
        next_index = (index + 1) % len(screens)
        self.options = replace(self.options, monitor=next_index + 1)
        self.move_overlay(screens[next_index])
        self.restore_overlay_topmost()
        logger.info("Overlay moved to monitor %s", next_index + 1)

    def move_overlay(self, display):
        screen = display.availableGeometry()
        margin = 16
        horizontal = self.options.position.split("-")[-1]
        x = {"left": screen.left() + margin, "right": screen.right() - self.width() - margin + 1,
             "center": screen.center().x() - self.width() // 2}[horizontal]
        if self.options.position.startswith("top"):
            y = screen.top() + margin
        elif self.options.position.startswith("bottom"):
            y = screen.bottom() - self.height() - margin + 1
        else:
            y = screen.center().y() - self.height() // 2
        self.move(x, y)

    def start_requested_mode(self):
        if self.options.mode == "preview":
            return
        if self.raw is None:
            self.set_status("Live input requires native Windows Python.")
            logger.warning("%s", self.status.text())
            return
        selector = self.options.device or "55D4:0461"
        self.refresh_devices()
        matches = []
        for index in range(1, self.devices.count()):
            device = self.devices.itemData(index)
            if self.requested_device_path is not None:
                if device.path == self.requested_device_path:
                    matches.append(index)
            elif selector == str(index) or device.label.upper().endswith(f"USB {selector.upper()}"):
                matches.append(index)
        if len(matches) != 1:
            self.set_status("Requested keyboard could not be uniquely identified. Use --list-devices.")
            logger.warning("%s", self.status.text())
            if self.tray is not None:
                self.tray.showMessage("Corne Live", self.status.text(), QSystemTrayIcon.MessageIcon.Warning)
            return
        self.devices.setCurrentIndex(matches[0])
        self.requested_device_path = self.devices.currentData().path
        if self.options.mode == "matrix":
            self.toggle_matrix()
        else:
            self.toggle_capture()
        if self.matrix is None and self.raw.selected is None and self.tray is not None:
            self.tray.showMessage("Corne Live", self.status.text(), QSystemTrayIcon.MessageIcon.Warning)

    def update_labels(self, layer: int):
        self.monitor_tap.reset()
        self.state.layer = layer
        self.state.clear()
        if self.idle_fade is not None:
            self.idle_fade.activity(held=False)
        if self.matrix is not None:
            self.inference.reset(layer)
            self.inferred_layers = {0, layer}
        self.render_labels()
        self.update_highlights()
        self.set_status(self.status.text())

    def set_light_show(self, enabled: bool):
        self.light_show = enabled
        self.options = replace(self.options, light_show=enabled)
        self.render_labels()

    def validate_runtime_setting(self, name, value):
        if name == "monitor" and value > len(QApplication.screens()):
            raise ValueError("Monitor is unavailable; use --list-monitors before launch.")
        if name == "layer" and value >= len(self.keymap.layers):
            raise ValueError("Layer is outside the current keymap.")

    def apply_runtime_setting(self, name, value):
        self.validate_runtime_setting(name, value)
        if name == "monitor":
            value = value or None
        self.options = replace(self.options, **{name: value})
        if name == "stdout":
            logger.setLevel(logging.INFO if value else logging.WARNING)
        elif name in {"fade", "fade_after", "fade_duration", "typing_delay", "typing_opacity", "opacity"}:
            capturing = self.matrix is not None or (self.raw is not None and self.raw.selected is not None)
            held = bool(self.inference.pressed if self.matrix is not None else self.state.held)
            self.idle_fade.reconfigure(
                opacity=self.options.opacity, delay=self.options.fade_after if self.options.fade else 0,
                duration=self.options.fade_duration, typing_opacity=self.options.typing_opacity,
                typing_delay=self.options.typing_delay, capturing=capturing, held=held,
            )
        elif name == "size":
            unit = self.options.key_unit
            padding = max(5, unit // 5)
            width = round((max(key.x for key in self.keymap.keys) + 1) * unit)
            height = round((max(key.y for key in self.keymap.keys) + 1) * unit)
            self.board.setFixedSize(width + 2 * padding, height + 2 * padding)
            for key in self.keymap.keys:
                self.buttons[key.position].setGeometry(
                    padding + round(key.x * unit), padding + round(key.y * unit),
                    unit - max(2, unit // 12), unit - max(2, unit // 12),
                )
                self.key_glows[key.position].setBlurRadius(max(8, unit // 2))
            self.badge.setFixedWidth(round(2.8 * unit))
            self.set_overlay_style(unit)
            self.render_labels()
            self.layout().activate()
            self.setFixedSize(self.sizeHint())
            self.move_overlay(self.screen())
        elif name == "font_size":
            self.render_labels()
        elif name == "light_show":
            self.tray_light_show.setChecked(value)
        elif name == "monitor":
            screens = QApplication.screens()
            display = QApplication.primaryScreen() if value is None else screens[value - 1]
            self.move_overlay(display)
        elif name == "position":
            self.move_overlay(self.screen())
        elif name == "monitor_switch_key":
            self.monitor_switch_code = shortcut_code(value)
            self.monitor_tap.reset()
        elif name == "layer":
            self.resync_layer(value)
        self.restore_overlay_topmost()

    def render_labels(self):
        layer = self.layer.currentIndex()
        active_layers = self.inferred_layers if self.inferred_layers is not None else {0, layer}
        top_layer = max(active_layers)
        unit = self.options.key_unit
        width = max(key.x for key in self.keymap.keys)
        for key in self.keymap.keys:
            position = key.position
            button = self.buttons[position]
            code = self.keymap.resolve(position, active_layers)
            inherited = top_layer != 0 and self.keymap.layers[top_layer].get(position) in {"KC_TRNS", "KC_TRANSPARENT"}
            color = spectrum_color(key.x, key.y, width) if self.light_show else key_color(code)
            label = self.keymap.label(position, layer, active_layers)
            button.setText(label)
            button.setToolTip(code)
            button.setStyleSheet(key_style(color, unit, label, font_percent=self.options.font_size,
                                           inherited=inherited,
                                           light_show=self.light_show, disabled=code == "KC_NO"))
            self.key_glows[position].setColor(color)

    def update_highlights(self):
        highlights = self.inference.pressed if self.matrix is not None else self.state.highlights()
        for position, button in self.buttons.items():
            active = position in highlights
            if bool(button.property("live")) != active:
                button.setProperty("live", active)
                button.style().unpolish(button)
                button.style().polish(button)
                button.update()
                self.key_glows[position].setEnabled(active)

    def refresh_devices(self):
        self.devices.clear()
        self.devices.addItem("Select your keyboard", None)
        try:
            for device in self.raw.devices():
                self.devices.addItem(device.label, device)
        except OSError as error:
            self.set_status(f"Could not enumerate keyboards: {error}")

    def toggle_capture(self):
        if self.raw.selected is not None:
            self.stop_capture("Input stopped · Manual layer selection")
            return
        device = self.devices.currentData()
        if device is None:
            self.set_status("Select the Corne receiver first.")
            return
        try:
            self.raw.start(device, int(self.winId()))
        except (OSError, ValueError) as error:
            self.set_status(str(error))
            logger.warning("Could not start raw input: %s", error)
            return
        self.capture.setText("Stop input")
        self.matrix_button.setEnabled(False)
        self.devices.setEnabled(False)
        self.refresh.setEnabled(False)
        self.set_status("Live output-key matches · Manual layer selection (base fallback)")
        logger.info("Raw input capture started")
        if self.idle_fade is not None:
            self.idle_fade.start()

    def stop_capture(self, message: str):
        if self.raw is not None and self.raw.selected is not None:
            logger.info("%s", message)
        self.monitor_tap.reset()
        if self.idle_fade is not None:
            self.idle_fade.stop()
        if self.raw is not None:
            self.raw.stop()
            self.capture.setText("Start input")
            self.devices.setEnabled(True)
            self.refresh.setEnabled(True)
            self.matrix_button.setEnabled(len(self.keymap.keys) == 46)
        self.state.clear()
        self.update_highlights()
        self.set_status(message)

    def toggle_matrix(self):
        if self.matrix is not None:
            self.stop_matrix("Matrix stopped · Manual layer selection")
            return
        device = self.devices.currentData()
        if device is None or "VID_55D4&PID_0461" not in device.path.upper():
            self.set_status("Select the W-CORNE receiver (55D4:0461) first.")
            return
        matrix = VialMatrix(set(self.buttons))
        try:
            matrix.open()
        except (OSError, ValueError, ImportError) as error:
            self.set_status(str(error))
            logger.warning("Could not start matrix capture: %s", error)
            return
        self.matrix = matrix
        self.inference.reset(self.layer.currentIndex())
        self.inferred_layers = {0, self.layer.currentIndex()}
        self.matrix_button.setText("Stop matrix")
        for index in range(self.layer.count()):
            self.layer.setItemText(index, f"Start layer {index}")
        self.capture.setEnabled(False)
        self.devices.setEnabled(False)
        self.refresh.setEnabled(False)
        self.next_unlock_check = monotonic() + 0.5
        self.render_labels()
        self.matrix_timer.start()
        logger.info("Matrix capture started")
        if self.idle_fade is not None:
            self.idle_fade.start()

    def poll_matrix(self):
        if self.matrix is None:
            return
        now = monotonic()
        try:
            if now >= self.next_unlock_check:
                self.matrix.check_unlocked()
                self.next_unlock_check = now + 0.5
            pressed = self.matrix.poll()
        except (OSError, ValueError) as error:
            logger.warning("Matrix capture failed: %s", error)
            self.stop_matrix(str(error))
            if self.tray is not None:
                self.tray.showMessage("Corne Live", self.status.text(), QSystemTrayIcon.MessageIcon.Warning)
            return
        if self.idle_fade is not None and pressed != self.inference.pressed:
            self.idle_fade.activity(held=bool(pressed))
            if pressed and not self.inference.pressed:
                self.restore_overlay_topmost()
        if self.monitor_switch_code and not self.options.configure and self.inference.ready:
            matches = False
            if len(pressed) == 1:
                assignment = self.keymap.resolve(next(iter(pressed)), self.inference.active_layers(now))
                matches = assignment.startswith("KC_") and self.monitor_switch_code in output_codes(assignment)
            if self.monitor_tap.observe(pressed, matches, now):
                self.next_monitor()
        layers = self.inference.observe(pressed, monotonic())
        if layers != self.inferred_layers:
            self.inferred_layers = layers
            self.render_labels()
        self.update_highlights()
        if self.inference.ready:
            text = f"Physical keys · Estimated layer {max(layers)} · Active layers " + ", ".join(map(str, sorted(layers)))
        else:
            text = "Physical keys · Release all keys to start layer inference"
        if self.status.text() != text:
            self.set_status(text)

    def stop_matrix(self, message: str):
        self.monitor_tap.reset()
        if self.idle_fade is not None:
            self.idle_fade.stop()
        self.matrix_timer.stop()
        if self.matrix is not None:
            self.matrix.close()
            self.matrix = None
            logger.info("Matrix capture stopped")
        self.inference.reset(self.layer.currentIndex())
        self.inferred_layers = None
        self.matrix_button.setText("Start matrix")
        for index in range(self.layer.count()):
            self.layer.setItemText(index, f"Layer {index}")
        self.capture.setEnabled(True)
        self.devices.setEnabled(True)
        self.refresh.setEnabled(True)
        self.state.clear()
        self.render_labels()
        self.update_highlights()
        self.set_status(message)

    def nativeEvent(self, event_type, message):
        if getattr(self, "raw", None) is not None and self.raw.selected is not None:
            from ctypes.wintypes import MSG
            from corne_live.devices.windows import WM_INPUT, WM_INPUT_DEVICE_CHANGE, GIDC_REMOVAL
            msg = MSG.from_address(int(message))
            if msg.message == WM_INPUT:
                event = self.raw.read(msg.lParam)
                if event is not None:
                    was_idle = not self.state.held
                    self.state.event(*event)
                    if self.monitor_switch_code and not self.options.configure:
                        matches = SCAN_CODES.get(event[0]) == self.monitor_switch_code
                        if self.monitor_tap.observe(self.state.held, matches, monotonic()):
                            self.next_monitor()
                    if self.idle_fade is not None:
                        self.idle_fade.activity(held=bool(self.state.held))
                        if was_idle and self.state.held:
                            self.restore_overlay_topmost()
                    self.update_highlights()
            elif msg.message == WM_INPUT_DEVICE_CHANGE and msg.wParam == GIDC_REMOVAL and self.raw.removed(msg.lParam):
                self.stop_capture("Keyboard disconnected · Refresh and select again")
                self.refresh_devices()
        return super().nativeEvent(event_type, message)

    def closeEvent(self, event):
        if self.idle_fade is not None:
            self.idle_fade.stop()
        self.matrix_timer.stop()
        if self.matrix is not None:
            self.matrix.close()
            self.inference.reset(self.layer.currentIndex())
        if self.raw is not None:
            self.raw.stop()
        if self.tray is not None:
            self.tray.hide()
        self.state.clear()
        super().closeEvent(event)
        # Tool windows do not always trigger Qt's last-window-close shutdown.
        QApplication.instance().quit()

    def set_paused(self, paused: bool):
        logger.info("Capture %s", "paused" if paused else "resumed")
        self.pause.setText("Resume preview" if paused else "Pause preview")
        self.board.setEnabled(not paused)
        self.layer.setEnabled(not paused)
        if paused:
            if self.matrix is not None:
                self.stop_matrix("Paused · Matrix stopped")
            self.stop_capture("Paused · Input stopped")
        if self.raw is not None:
            self.capture.setEnabled(not paused)
            self.devices.setEnabled(not paused)
            self.refresh.setEnabled(not paused)
            self.matrix_button.setEnabled(not paused and len(self.keymap.keys) == 46)
        if self.tray is not None:
            self.tray_pause.setText("Resume" if paused else "Pause")
        if not paused:
            self.set_status("Manual layer selection · Input stopped")
            if not self.options.configure:
                self.start_requested_mode()


def run(path: Path | None = None, options: Options | None = None, *, parent_token: Path | None = None, config_path: Path | None = None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [Corne Live] %(message)s",
                        datefmt="%H:%M:%S")
    app = QApplication([])
    options = options if options is not None else Options()
    logger.setLevel(logging.INFO if options.stdout else logging.WARNING)
    try:
        keymap = load_vial(path) if path is not None else None
        if options.monitor is not None and not 1 <= options.monitor <= len(app.screens()):
            raise ValueError("Invalid monitor number. Use --list-monitors to see available displays.")
        if options.mode == "matrix" and keymap is None:
            raise ValueError("Matrix mode requires a local Vial export.")
        if not options.configure and not QSystemTrayIcon.isSystemTrayAvailable():
            raise ValueError("A system tray is required for the compact overlay. Use --configure to show controls.")
        preview = Preview(keymap, options)
    except (OSError, ValueError) as error:
        logger.error("Could not start Corne Live: %s", error)
        QMessageBox.critical(None, "Could not start Corne Live", str(error))
        return 1
    if not options.configure:
        preview.place_overlay()
    preview.show()
    logger.info("Started | mode %s | idle fade %.2fs | typing opacity %.0f%%",
                options.mode, options.fade_after if options.fade else 0, options.typing_opacity * 100)
    interrupted = False

    def request_interrupt(signum, frame):
        nonlocal interrupted
        interrupted = True

    def check_shutdown():
        if interrupted or (parent_token is not None and not parent_token.exists()):
            preview.close()
            app.exit(130)

    # Give Python periodic execution time while Qt owns the event loop, and
    # observe WSL launcher shutdown even if Windows receives no console signal.
    previous_handler = signal.signal(signal.SIGINT, request_interrupt)
    shutdown_timer = QTimer(app)
    shutdown_timer.setInterval(100)
    shutdown_timer.timeout.connect(check_shutdown)
    shutdown_timer.start()
    def start_capture():
        preview.start_requested_mode()
        preview.restore_overlay_topmost()
        preview.log_status()

    status_timer = QTimer(app)
    status_timer.setInterval(5000)
    status_timer.timeout.connect(preview.restore_overlay_topmost)
    status_timer.timeout.connect(preview.log_status)
    status_timer.start()
    if not options.configure:
        runtime = RuntimeConfig(preview, config_path)
    QTimer.singleShot(0, start_capture)
    try:
        return app.exec()
    finally:
        if not options.configure:
            runtime.timer.stop()
        status_timer.stop()
        shutdown_timer.stop()
        signal.signal(signal.SIGINT, previous_handler)
        logger.info("Stopped")
