from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.metronome.service import MetronomeService


class MetronomePage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._service = MetronomeService()
        self._beat_dots: list[QLabel] = []

        self._device_combo = QComboBox()
        outputs = self._service.output_devices()
        default_row = 0
        for i, (idx, name) in enumerate(outputs):
            self._device_combo.addItem(f"{idx}: {name}", idx)
            if "Динамики" in name or "Speakers" in name:
                default_row = i
        if outputs:
            self._device_combo.setCurrentIndex(default_row)

        self._toggle_btn = QPushButton("Start")
        self._toggle_btn.setCheckable(True)
        self._toggle_btn.clicked.connect(self._on_toggle)

        self._bpm_label = QLabel("120 BPM")
        self._bpm_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._bpm_label.setStyleSheet("font-size: 52px; font-weight: 700;")

        self._bpm_slider = QSlider(Qt.Orientation.Horizontal)
        self._bpm_slider.setRange(40, 240)
        self._bpm_slider.setValue(120)
        self._bpm_slider.valueChanged.connect(self._on_bpm_changed)

        self._beats_spin = QSpinBox()
        self._beats_spin.setRange(1, 12)
        self._beats_spin.setValue(4)
        self._beats_spin.valueChanged.connect(self._on_beats_changed)

        self._volume_slider = QSlider(Qt.Orientation.Horizontal)
        self._volume_slider.setRange(0, 100)
        self._volume_slider.setValue(50)
        self._volume_slider.valueChanged.connect(self._on_volume_changed)

        top_row = QHBoxLayout()
        top_row.addWidget(self._device_combo, 1)
        top_row.addWidget(self._toggle_btn)

        controls_row = QHBoxLayout()
        controls_row.addWidget(QLabel("Размер такта:"))
        controls_row.addWidget(self._beats_spin)
        controls_row.addSpacing(16)
        controls_row.addWidget(QLabel("Громкость:"))
        controls_row.addWidget(self._volume_slider, 1)

        self._dots_row = QHBoxLayout()
        self._dots_row.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QVBoxLayout(self)
        layout.addLayout(top_row)
        layout.addStretch(1)
        layout.addWidget(self._bpm_label)
        layout.addWidget(self._bpm_slider)
        layout.addLayout(controls_row)
        layout.addSpacing(20)
        layout.addLayout(self._dots_row)
        layout.addStretch(1)

        self._rebuild_dots(4)

        self._timer = QTimer(self)
        self._timer.setInterval(25)
        self._timer.timeout.connect(self._on_tick)

    def _rebuild_dots(self, beats: int) -> None:
        while self._dots_row.count():
            item = self._dots_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._beat_dots.clear()

        for i in range(beats):
            dot = QLabel(str(i + 1))
            dot.setFixedSize(44, 44)
            dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._dots_row.addWidget(dot)
            self._beat_dots.append(dot)
        self._highlight_beat(-1)

    def _highlight_beat(self, beat: int) -> None:
        for i, dot in enumerate(self._beat_dots):
            if i == beat:
                color = "#ef4444" if i == 0 else "#3b82f6"
                dot.setStyleSheet(
                    f"background-color: {color}; color: white; border-radius: 22px; font-weight: 700;"
                )
            else:
                dot.setStyleSheet(
                    "background-color: #242936; color: #9299a8; border-radius: 22px; font-weight: 600;"
                )

    def _on_bpm_changed(self, value: int) -> None:
        self._bpm_label.setText(f"{value} BPM")
        self._service.configure(bpm=value)

    def _on_beats_changed(self, value: int) -> None:
        self._service.configure(beats_per_bar=value)
        self._rebuild_dots(value)

    def _on_volume_changed(self, value: int) -> None:
        self._service.configure(volume=value / 100.0)

    def _on_toggle(self, checked: bool) -> None:
        if checked:
            device = self._device_combo.currentData()
            self._service.configure(
                bpm=self._bpm_slider.value(),
                beats_per_bar=self._beats_spin.value(),
                volume=self._volume_slider.value() / 100.0,
            )
            self._service.start(device=device)
            self._toggle_btn.setText("Stop")
            self._timer.start()
        else:
            self._timer.stop()
            self._service.stop()
            self._toggle_btn.setText("Start")
            self._highlight_beat(-1)

    def _on_tick(self) -> None:
        self._highlight_beat(self._service.current_beat())

    def hideEvent(self, event) -> None:
        if self._toggle_btn.isChecked():
            self._toggle_btn.click()
        super().hideEvent(event)
