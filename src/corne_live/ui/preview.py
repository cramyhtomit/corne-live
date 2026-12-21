from pathlib import Path
import sys
from time import monotonic

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton,
    QSlider, QVBoxLayout, QWidget, QMessageBox,
)

from corne_live.state.keypress import PressState
from corne_live.state.layers import LayerInference
from corne_live.devices.vial_matrix import VialMatrix
from corne_live.keymap.fixture import synthetic_keymap
from corne_live.keymap.model import Keymap
from corne_live.keymap.vial import load_vial


class Preview(QWidget):
    def __init__(self, keymap: Keymap | None = None):
        super().__init__()
        self.keymap = keymap if keymap is not None else synthetic_keymap()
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
            QPushButton[keycap="true"] { padding: 0; background: #202c34;
                border: 1px solid #48616a; border-bottom: 3px solid #31464f;
                font-weight: 600; font-size: 12px; }
            QPushButton[keycap="true"]:pressed, QPushButton[live="true"] { background: #85e2bd; color: #122a23;
                border-color: #85e2bd; }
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
        unit = 58
        width = round((max(key.x for key in self.keymap.keys) + 1) * unit)
        height = round((max(key.y for key in self.keymap.keys) + 1) * unit)
        self.board.setFixedSize(width, height)
        self.board.setStyleSheet("QFrame { background: transparent; }")
        self.buttons = {}
        for key in self.keymap.keys:
            button = QPushButton(self.board)
            button.setProperty("keycap", True)
            button.setGeometry(round(key.x * unit), round(key.y * unit), unit - 5, unit - 5)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.buttons[key.position] = button
        root.addWidget(self.board)
        controls = QHBoxLayout()
        controls.addWidget(QLabel("Opacity"))
        opacity = QSlider(Qt.Orientation.Horizontal)
        opacity.setRange(35, 100)
        opacity.setValue(90)
        opacity.valueChanged.connect(lambda value: self.setWindowOpacity(value / 100))
        controls.addWidget(opacity)
        self.pause = QPushButton("Pause preview")
        self.pause.setCheckable(True)
        self.pause.toggled.connect(self.set_paused)
        controls.addWidget(self.pause)
        root.addLayout(controls)
        self.layer.currentIndexChanged.connect(self.update_labels)
        self.update_labels(0)
        self.setWindowOpacity(0.9)
        self.setFixedSize(self.sizeHint())

    def update_labels(self, layer: int):
        self.state.layer = layer
        self.state.clear()
        if self.matrix is not None:
            self.inference.reset(layer)
            self.inferred_layers = {0, layer}
        self.render_labels()
        self.update_highlights()

    def render_labels(self):
        layer = self.layer.currentIndex()
        for position, button in self.buttons.items():
            button.setText(self.keymap.label(position, layer, self.inferred_layers))
            if self.inferred_layers is None:
                button.setToolTip(self.keymap.layers[layer][position])
            else:
                button.setToolTip(self.keymap.resolve(position, self.inferred_layers))

    def update_highlights(self):
        highlights = self.inference.pressed if self.matrix is not None else self.state.highlights()
        for position, button in self.buttons.items():
            active = position in highlights
            if bool(button.property("live")) != active:
                button.setProperty("live", active)
                button.style().unpolish(button)
                button.style().polish(button)
                button.update()

    def refresh_devices(self):
        self.devices.clear()
        self.devices.addItem("Select your keyboard", None)
        try:
            for device in self.raw.devices():
                self.devices.addItem(device.label, device)
        except OSError as error:
            self.status.setText(f"Could not enumerate keyboards: {error}")

    def toggle_capture(self):
        if self.raw.selected is not None:
            self.stop_capture("Input stopped · Manual layer selection")
            return
        device = self.devices.currentData()
        if device is None:
            self.status.setText("Select the Corne receiver first.")
            return
        try:
            self.raw.start(device, int(self.winId()))
        except (OSError, ValueError) as error:
            self.status.setText(str(error))
            return
        self.capture.setText("Stop input")
        self.matrix_button.setEnabled(False)
        self.devices.setEnabled(False)
        self.refresh.setEnabled(False)
        self.status.setText("Live output-key matches · Manual layer selection (base fallback)")

    def stop_capture(self, message: str):
        if self.raw is not None:
            self.raw.stop()
            self.capture.setText("Start input")
            self.devices.setEnabled(True)
            self.refresh.setEnabled(True)
            self.matrix_button.setEnabled(len(self.keymap.keys) == 46)
        self.state.clear()
        self.update_highlights()
        self.status.setText(message)

    def toggle_matrix(self):
        if self.matrix is not None:
            self.stop_matrix("Matrix stopped · Manual layer selection")
            return
        device = self.devices.currentData()
        if device is None or "VID_55D4&PID_0461" not in device.path.upper():
            self.status.setText("Select the W-CORNE receiver (55D4:0461) first.")
            return
        matrix = VialMatrix(set(self.buttons))
        try:
            matrix.open()
        except (OSError, ValueError, ImportError) as error:
            self.status.setText(str(error))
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
            self.stop_matrix(str(error))
            return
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
            self.status.setText(text)

    def stop_matrix(self, message: str):
        self.matrix_timer.stop()
        if self.matrix is not None:
            self.matrix.close()
            self.matrix = None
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
        self.status.setText(message)

    def nativeEvent(self, event_type, message):
        if getattr(self, "raw", None) is not None and self.raw.selected is not None:
            from ctypes.wintypes import MSG
            from corne_live.devices.windows import WM_INPUT, WM_INPUT_DEVICE_CHANGE, GIDC_REMOVAL
            msg = MSG.from_address(int(message))
            if msg.message == WM_INPUT:
                event = self.raw.read(msg.lParam)
                if event is not None:
                    self.state.event(*event)
                    self.update_highlights()
            elif msg.message == WM_INPUT_DEVICE_CHANGE and msg.wParam == GIDC_REMOVAL and self.raw.removed(msg.lParam):
                self.stop_capture("Keyboard disconnected · Refresh and select again")
                self.refresh_devices()
        return super().nativeEvent(event_type, message)

    def closeEvent(self, event):
        self.matrix_timer.stop()
        if self.matrix is not None:
            self.matrix.close()
            self.inference.reset(self.layer.currentIndex())
        if self.raw is not None:
            self.raw.stop()
        self.state.clear()
        super().closeEvent(event)

    def set_paused(self, paused: bool):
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
        if not paused:
            self.status.setText("Manual layer selection · Input stopped")


def run(path: Path | None = None):
    app = QApplication([])
    try:
        keymap = load_vial(path) if path is not None else None
    except (OSError, ValueError) as error:
        QMessageBox.critical(None, "Could not open Vial export", str(error))
        return 1
    preview = Preview(keymap)
    preview.show()
    return app.exec()
