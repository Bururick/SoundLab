from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class TrackEditDialog(QDialog):
    def __init__(self, track_data: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Редактировать карточку")
        self.resize(520, 480)
        self.setStyleSheet(
            """
            QDialog {
                background-color: #161a22;
                color: #e5e7eb;
            }
            QLineEdit, QDoubleSpinBox, QTextEdit {
                background-color: #1f2532;
                color: #f3f4f6;
                border: 1px solid #333b4d;
                border-radius: 6px;
                padding: 6px 8px;
            }
            QPushButton {
                background-color: #262c3a;
                color: #f3f4f6;
                border: 1px solid #3a4254;
                border-radius: 6px;
                padding: 6px 12px;
            }
            QPushButton:hover {
                background-color: #323a4d;
            }
            """
        )

        self.title_edit = QLineEdit(str(track_data.get("title") or ""))
        self.artist_edit = QLineEdit(str(track_data.get("artist") or ""))

        self.bpm_spin = QDoubleSpinBox()
        self.bpm_spin.setRange(0.0, 300.0)
        self.bpm_spin.setDecimals(1)
        self.bpm_spin.setSingleStep(1.0)
        self.bpm_spin.setSpecialValueText("—")
        bpm_val = track_data.get("bpm")
        self.bpm_spin.setValue(float(bpm_val) if bpm_val is not None else 0.0)

        self.key_edit = QLineEdit(str(track_data.get("musical_key") or ""))
        self.tuning_edit = QLineEdit(str(track_data.get("guitar_tuning") or "Standard"))

        self.duration_spin = QDoubleSpinBox()
        self.duration_spin.setRange(0.0, 86400.0)
        self.duration_spin.setDecimals(1)
        self.duration_spin.setSingleStep(1.0)
        self.duration_spin.setSpecialValueText("—")
        dur_val = track_data.get("duration")
        self.duration_spin.setValue(float(dur_val) if dur_val is not None else 0.0)

        self.file_path_edit = QLineEdit(str(track_data.get("file_path") or ""))
        file_btn = QPushButton("...")
        file_btn.setFixedWidth(38)
        file_btn.clicked.connect(self._pick_audio_file)
        file_row = QHBoxLayout()
        file_row.addWidget(self.file_path_edit, 1)
        file_row.addWidget(file_btn)

        self.cover_path_edit = QLineEdit(str(track_data.get("cover_path") or ""))
        cover_btn = QPushButton("...")
        cover_btn.setFixedWidth(38)
        cover_btn.clicked.connect(self._pick_cover_file)
        cover_row = QHBoxLayout()
        cover_row.addWidget(self.cover_path_edit, 1)
        cover_row.addWidget(cover_btn)

        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Описание, аккорды, строй, заметки по сведению...")
        self.notes_edit.setPlainText(str(track_data.get("notes") or ""))

        form = QFormLayout()
        form.addRow("Название:", self.title_edit)
        form.addRow("Исполнитель:", self.artist_edit)
        form.addRow("BPM:", self.bpm_spin)
        form.addRow("Тональность:", self.key_edit)
        form.addRow("Строй гитары:", self.tuning_edit)
        form.addRow("Длительность (с):", self.duration_spin)
        form.addRow("Аудиофайл:", file_row)
        form.addRow("Обложка:", cover_row)
        form.addRow("Описание / заметки:", self.notes_edit)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _pick_audio_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Выбрать аудиофайл",
            self.file_path_edit.text(),
            "Audio (*.mp3 *.wav *.flac *.ogg *.m4a);;All Files (*)",
        )
        if path:
            self.file_path_edit.setText(path)

    def _pick_cover_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Выбрать обложку",
            self.cover_path_edit.text(),
            "Images (*.png *.jpg *.jpeg *.webp);;All Files (*)",
        )
        if path:
            self.cover_path_edit.setText(path)

    def get_values(self) -> dict:
        bpm_val = self.bpm_spin.value()
        dur_val = self.duration_spin.value()
        return {
            "title": self.title_edit.text().strip(),
            "artist": self.artist_edit.text().strip(),
            "bpm": bpm_val if bpm_val > 0 else None,
            "musical_key": self.key_edit.text().strip(),
            "guitar_tuning": self.tuning_edit.text().strip() or "Standard",
            "duration": dur_val if dur_val > 0 else None,
            "file_path": self.file_path_edit.text().strip(),
            "cover_path": self.cover_path_edit.text().strip(),
            "notes": self.notes_edit.toPlainText().strip(),
        }
