from pathlib import Path

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.analyzer.service import run_and_save_analysis
from app.library.service import get_all_tracks


class _AnalysisWorker(QThread):
    finished_ok = Signal(object, int, object, bool)
    failed = Signal(str)

    def __init__(self, file_path: str, track_id: int | None, apply_to_track: bool):
        super().__init__()
        self.file_path = file_path
        self.track_id = track_id
        self.apply_to_track = apply_to_track

    def run(self) -> None:
        try:
            was_unlinked = self.track_id is None
            data, record_id, resolved_track_id = run_and_save_analysis(
                file_path=self.file_path,
                track_id=self.track_id,
                apply_to_track=self.apply_to_track,
                create_if_missing=True,
            )
            created_track = was_unlinked and resolved_track_id is not None
            self.finished_ok.emit(data, record_id, resolved_track_id, created_track)
        except Exception as exc:
            self.failed.emit(str(exc))


class AnalyzerPage(QWidget):
    def __init__(self):
        super().__init__()
        self._worker: _AnalysisWorker | None = None
        self.setup_ui()
        self.reload_tracks()

    def setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(45, 40, 45, 40)
        layout.setSpacing(18)

        heading = QLabel("Анализатор аудио")
        heading.setObjectName("pageTitle")

        description = QLabel(
            "Определение BPM, тональности, размера, длительности и уровней с сохранением в БД"
        )
        description.setObjectName("pageDescription")

        layout.addWidget(heading)
        layout.addWidget(description)

        form_card = QFrame()
        form_card.setObjectName("analyzerCard")
        form_layout = QVBoxLayout(form_card)
        form_layout.setSpacing(12)

        track_row = QHBoxLayout()
        track_label = QLabel("Трек:")
        track_label.setFixedWidth(100)
        self.track_combo = QComboBox()
        self.track_combo.currentIndexChanged.connect(self._on_track_selected)
        track_row.addWidget(track_label)
        track_row.addWidget(self.track_combo, 1)
        form_layout.addLayout(track_row)

        file_row = QHBoxLayout()
        file_label = QLabel("Аудиофайл:")
        file_label.setFixedWidth(100)
        self.file_label = QLabel("Файл не выбран")
        self.file_label.setObjectName("mutedLabel")
        self.pick_button = QPushButton("Выбрать файл")
        self.pick_button.clicked.connect(self._pick_file)
        file_row.addWidget(file_label)
        file_row.addWidget(self.file_label, 1)
        file_row.addWidget(self.pick_button)
        form_layout.addLayout(file_row)

        self.apply_checkbox = QCheckBox(
            "Обновить BPM, тональность и длительность в карточке трека"
        )
        self.apply_checkbox.setChecked(True)
        form_layout.addWidget(self.apply_checkbox)

        actions = QHBoxLayout()
        self.run_button = QPushButton("Запустить анализ")
        self.run_button.setObjectName("primaryButton")
        self.run_button.setFixedHeight(42)
        self.run_button.clicked.connect(self._start_analysis)

        self.refresh_button = QPushButton("Обновить список треков")
        self.refresh_button.setFixedHeight(42)
        self.refresh_button.clicked.connect(self.reload_tracks)

        actions.addWidget(self.run_button)
        actions.addWidget(self.refresh_button)
        form_layout.addLayout(actions)

        layout.addWidget(form_card)

        metrics_card = QFrame()
        metrics_card.setObjectName("analyzerCard")
        grid = QGridLayout(metrics_card)
        grid.setSpacing(14)

        self.bpm_value = QLabel("—")
        self.key_value = QLabel("—")
        self.time_sig_value = QLabel("—")
        self.duration_value = QLabel("—")
        self.rms_value = QLabel("—")
        self.peak_value = QLabel("—")

        items = [
            ("BPM", self.bpm_value, 0, 0),
            ("Тональность", self.key_value, 0, 1),
            ("Размер", self.time_sig_value, 0, 2),
            ("Длительность", self.duration_value, 1, 0),
            ("RMS", self.rms_value, 1, 1),
            ("Peak", self.peak_value, 1, 2),
        ]
        for title, widget, r, c in items:
            lbl = QLabel(title)
            lbl.setObjectName("mutedLabel")
            widget.setObjectName("metricValue")
            box = QVBoxLayout()
            box.addWidget(lbl)
            box.addWidget(widget)
            grid.addLayout(box, r, c)

        layout.addWidget(metrics_card)

        self.status_label = QLabel("Готов к запуску")
        self.status_label.setObjectName("mutedLabel")
        layout.addWidget(self.status_label)
        layout.addStretch()

        self.setStyleSheet("""
            #analyzerCard {
                background-color: #191c23;
                border: 1px solid #292d37;
                border-radius: 12px;
                padding: 16px;
            }
            #mutedLabel {
                color: #9299a8;
                font-size: 13px;
            }
            #metricValue {
                color: white;
                font-size: 20px;
                font-weight: bold;
            }
            QPushButton {
                background-color: #343c50;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 10px 16px;
            }
            QPushButton:hover {
                background-color: #46516b;
            }
            #primaryButton {
                background-color: #4b6cb7;
                font-weight: bold;
            }
            #primaryButton:hover {
                background-color: #5c7fd1;
            }
        """)

    def reload_tracks(self) -> None:
        current_id = self.track_combo.currentData()
        self.track_combo.blockSignals(True)
        self.track_combo.clear()
        self.track_combo.addItem("Без привязки к треку", None)

        for track in get_all_tracks():
            label = f"{track.title} — {track.artist}" if track.artist else track.title
            self.track_combo.addItem(label, track.id)

        if current_id is not None:
            idx = self.track_combo.findData(current_id)
            if idx >= 0:
                self.track_combo.setCurrentIndex(idx)
        self.track_combo.blockSignals(False)
        self._on_track_selected()

    def _on_track_selected(self) -> None:
        track_id = self.track_combo.currentData()
        if track_id is None:
            return
        for track in get_all_tracks():
            if track.id == track_id and track.file_path:
                self.file_label.setText(track.file_path)
                break

    def _pick_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Выбрать аудиофайл",
            "",
            "Аудиофайлы (*.wav *.mp3 *.flac *.ogg *.m4a);;Все файлы (*)",
        )
        if path:
            self.file_label.setText(path)

    def _start_analysis(self) -> None:
        file_path = self.file_label.text().strip()
        if not file_path or file_path == "Файл не выбран" or not Path(file_path).exists():
            QMessageBox.warning(self, "Нет файла", "Сначала выбери существующий аудиофайл.")
            return

        track_id = self.track_combo.currentData()
        apply_to_track = self.apply_checkbox.isChecked() and track_id is not None

        self.run_button.setEnabled(False)
        self.pick_button.setEnabled(False)
        self.status_label.setText("Анализирую аудиофайл...")

        self._worker = _AnalysisWorker(file_path, track_id, apply_to_track)
        self._worker.finished_ok.connect(self._on_analysis_done)
        self._worker.failed.connect(self._on_analysis_failed)
        self._worker.start()

    def _on_analysis_done(
        self,
        data,
        record_id: int,
        resolved_track_id: int | None,
        created_track: bool,
    ) -> None:
        self.bpm_value.setText(f"{data.bpm:g}")
        self.key_value.setText(data.musical_key)
        self.time_sig_value.setText(getattr(data, "time_signature", "4/4"))
        minutes = int(data.duration // 60)
        seconds = int(data.duration % 60)
        self.duration_value.setText(f"{minutes}:{seconds:02d}")
        self.rms_value.setText(f"{data.rms_db} dB")
        self.peak_value.setText(f"{data.peak_db} dB")

        if created_track and resolved_track_id is not None:
            self.reload_tracks()
            idx = self.track_combo.findData(resolved_track_id)
            if idx >= 0:
                self.track_combo.blockSignals(True)
                self.track_combo.setCurrentIndex(idx)
                self.track_combo.blockSignals(False)
            self.status_label.setText(
                f"Создана карточка трека и сохранено в AnalysisResult (id={record_id})"
            )
        else:
            self.status_label.setText(f"Сохранено в AnalysisResult (id={record_id})")

        self.run_button.setEnabled(True)
        self.pick_button.setEnabled(True)

    def _on_analysis_failed(self, error_msg: str) -> None:
        self.status_label.setText("Ошибка анализа")
        self.run_button.setEnabled(True)
        self.pick_button.setEnabled(True)
        QMessageBox.critical(self, "Ошибка анализа", error_msg)
