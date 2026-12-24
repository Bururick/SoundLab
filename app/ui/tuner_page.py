from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from app.tuner.service import TunerService


class TunerPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._service = TunerService()

        self._device_combo = QComboBox()
        for idx, name in self._service.input_devices():
            self._device_combo.addItem(f"{idx}: {name}", idx)

        self._toggle_btn = QPushButton("Start")
        self._toggle_btn.setCheckable(True)
        self._toggle_btn.clicked.connect(self._on_toggle)

        self._note_label = QLabel("--")
        self._note_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._note_label.setStyleSheet("font-size: 64px; font-weight: 700;")

        self._freq_label = QLabel("0.0 Hz · 0.0 cents")
        self._freq_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._cents_slider = QSlider(Qt.Orientation.Horizontal)
        self._cents_slider.setRange(-50, 50)
        self._cents_slider.setValue(0)
        self._cents_slider.setEnabled(False)

        top_row = QHBoxLayout()
        top_row.addWidget(self._device_combo, 1)
        top_row.addWidget(self._toggle_btn)

        layout = QVBoxLayout(self)
        layout.addLayout(top_row)
        layout.addStretch(1)
        layout.addWidget(self._note_label)
        layout.addWidget(self._freq_label)
        layout.addWidget(self._cents_slider)
        layout.addStretch(1)

        self._timer = QTimer(self)
        self._timer.setInterval(60)
        self._timer.timeout.connect(self._on_tick)

    def _on_toggle(self, checked: bool) -> None:
        if checked:
            device = self._device_combo.currentData()
            self._service.start(device=device)
            self._toggle_btn.setText("Stop")
            self._timer.start()
        else:
            self._timer.stop()
            self._service.stop()
            self._toggle_btn.setText("Start")
            self._note_label.setText("--")
            self._freq_label.setText("0.0 Hz · 0.0 cents")
            self._cents_slider.setValue(0)

    def _on_tick(self) -> None:
        reading = self._service.read()
        if reading.frequency_hz is None or reading.octave is None:
            self._note_label.setText("--")
            self._freq_label.setText("Listening...")
            self._cents_slider.setValue(0)
            return

        self._note_label.setText(f"{reading.note}{reading.octave}")
        self._freq_label.setText(f"{reading.frequency_hz:.1f} Hz · {reading.cents:+.1f} cents")
        clamped = max(-50, min(50, int(round(reading.cents))))
        self._cents_slider.setValue(clamped)

    def hideEvent(self, event) -> None:
        if self._toggle_btn.isChecked():
            self._toggle_btn.click()
        super().hideEvent(event)
