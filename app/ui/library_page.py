from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.library.card_io import (
    CARD_EXTENSION,
    CardIOError,
    export_track_card,
    import_track_card,
)
from app.library.service import (
    get_all_tracks,
    search_tracks,
    update_track,
)

try:
    from app.library.service import delete_track as _service_delete_track
except ImportError:
    _service_delete_track = None


def _remove_track(track_id: int) -> None:
    if _service_delete_track is not None:
        _service_delete_track(track_id)
        return

    from app.database.connection import SessionLocal
    from app.database.models import Track

    with SessionLocal() as db:
        track = db.query(Track).filter(Track.id == track_id).first()
        if track is None:
            return
        db.delete(track)
        db.commit()


class TrackEditDialog(QDialog):
    def __init__(self, track, parent=None):
        super().__init__(parent)
        self.track = track

        self.setWindowTitle("Редактировать карточку")
        self.setMinimumSize(540, 520)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        form = QFormLayout()
        form.setSpacing(10)

        self.title_edit = QLineEdit(self.track.title or "")
        self.artist_edit = QLineEdit(self.track.artist or "")

        self.bpm_spin = QDoubleSpinBox()
        self.bpm_spin.setRange(0.0, 300.0)
        self.bpm_spin.setDecimals(1)
        self.bpm_spin.setSingleStep(1.0)
        self.bpm_spin.setSpecialValueText("Не указано")
        self.bpm_spin.setValue(float(self.track.bpm) if self.track.bpm is not None else 0.0)

        self.key_edit = QLineEdit(self.track.musical_key or "")

        self.duration_spin = QDoubleSpinBox()
        self.duration_spin.setRange(0.0, 86400.0)
        self.duration_spin.setDecimals(1)
        self.duration_spin.setSingleStep(1.0)
        self.duration_spin.setSpecialValueText("Не указано")
        self.duration_spin.setValue(
            float(self.track.duration) if self.track.duration is not None else 0.0
        )

        self.tuning_edit = QLineEdit(self.track.guitar_tuning or "Standard")

        self.file_path_edit = QLineEdit(self.track.file_path or "")
        file_btn = QPushButton("...")
        file_btn.setFixedWidth(42)
        file_btn.clicked.connect(self._pick_audio_file)
        file_row = QHBoxLayout()
        file_row.addWidget(self.file_path_edit, 1)
        file_row.addWidget(file_btn)

        self.cover_path_edit = QLineEdit(self.track.cover_path or "")
        cover_btn = QPushButton("...")
        cover_btn.setFixedWidth(42)
        cover_btn.clicked.connect(self._pick_cover_file)
        cover_row = QHBoxLayout()
        cover_row.addWidget(self.cover_path_edit, 1)
        cover_row.addWidget(cover_btn)

        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText(
            "Описание композиции, аккорды, строй, заметки..."
        )
        self.notes_edit.setPlainText(self.track.notes or "")
        self.notes_edit.setMinimumHeight(120)

        form.addRow("Название:", self.title_edit)
        form.addRow("Исполнитель:", self.artist_edit)
        form.addRow("BPM:", self.bpm_spin)
        form.addRow("Тональность:", self.key_edit)
        form.addRow("Длительность (с):", self.duration_spin)
        form.addRow("Строй гитары:", self.tuning_edit)
        form.addRow("Аудиофайл:", file_row)
        form.addRow("Обложка:", cover_row)
        form.addRow("Описание:", self.notes_edit)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.setStyleSheet("""
            QDialog {
                background-color: #111318;
                color: white;
            }
            QLabel {
                color: #c5ccd9;
                font-size: 13px;
            }
            QLineEdit, QDoubleSpinBox, QTextEdit {
                background-color: #191c23;
                color: white;
                border: 1px solid #2e3545;
                border-radius: 7px;
                padding: 8px 10px;
                font-size: 13px;
            }
            QLineEdit:focus, QDoubleSpinBox:focus, QTextEdit:focus {
                border: 1px solid #596783;
            }
            QPushButton {
                background-color: #343c50;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 9px 14px;
            }
            QPushButton:hover {
                background-color: #46516b;
            }
        """)

    def _pick_audio_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Выбрать аудиофайл",
            self.file_path_edit.text(),
            "Audio (*.mp3 *.wav *.flac *.ogg *.m4a);;All Files (*)",
        )
        if path:
            self.file_path_edit.setText(path)

    def _pick_cover_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Выбрать обложку",
            self.cover_path_edit.text(),
            "Изображения (*.png *.jpg *.jpeg *.webp)",
        )
        if path:
            self.cover_path_edit.setText(path)

    def _on_accept(self):
        if not self.title_edit.text().strip():
            QMessageBox.warning(
                self,
                "Ошибка",
                "Название трека не может быть пустым.",
            )
            return
        self.accept()

    def get_values(self) -> dict:
        bpm_val = self.bpm_spin.value()
        duration_val = self.duration_spin.value()
        return {
            "title": self.title_edit.text().strip(),
            "artist": self.artist_edit.text().strip() or None,
            "bpm": bpm_val if bpm_val > 0 else None,
            "musical_key": self.key_edit.text().strip() or None,
            "duration": duration_val if duration_val > 0 else None,
            "guitar_tuning": self.tuning_edit.text().strip() or "Standard",
            "file_path": self.file_path_edit.text().strip() or None,
            "cover_path": self.cover_path_edit.text().strip() or None,
            "notes": self.notes_edit.toPlainText().strip() or None,
        }


class TrackCard(QFrame):
    def __init__(self, track, parent=None, on_changed=None):
        super().__init__(parent)

        self.track = track
        self._on_changed = on_changed
        self.setObjectName("trackCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedWidth(220)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 15)
        layout.setSpacing(9)

        self.cover = QLabel()
        self.cover.setFixedSize(194, 194)
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover.setObjectName("cover")

        self.load_cover()

        layout.addWidget(self.cover)

        title = QLabel(track.title)
        title.setObjectName("cardTitle")
        title.setWordWrap(True)

        layout.addWidget(title)

        artist = QLabel(track.artist or "Неизвестный исполнитель")
        artist.setObjectName("cardArtist")

        layout.addWidget(artist)

        info = QHBoxLayout()

        bpm = QLabel(
            f"{track.bpm:g} BPM" if track.bpm is not None else "BPM —"
        )

        key = QLabel(track.musical_key or "Тональность —")

        bpm.setObjectName("cardInfo")
        key.setObjectName("cardInfo")

        info.addWidget(bpm)
        info.addWidget(key)

        layout.addLayout(info)

    def load_cover(self):
        if self.track.cover_path:
            path = Path(self.track.cover_path)

            if path.exists():
                pixmap = QPixmap(str(path))

                self.cover.setPixmap(
                    pixmap.scaled(
                        194, 194,
                        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
                return

        self.cover.setText("♫")
        self.cover.setStyleSheet("""
            background-color: #292f40;
            color: #8995b5;
            font-size: 65px;
            border-radius: 8px;
        """)

    def _notify_parent_reload(self):
        if callable(self._on_changed):
            self._on_changed()
            return

        ancestor = self.parent()
        while ancestor is not None:
            if hasattr(ancestor, "load_tracks"):
                ancestor.load_tracks()
                return
            ancestor = ancestor.parent()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            dialog = TrackDetailsDialog(self.track, self)
            dialog.exec()
            self._notify_parent_reload()

        super().mousePressEvent(event)


class TrackDetailsDialog(QDialog):
    def __init__(self, track, parent=None):
        super().__init__(parent)

        self.track = track
        self.deleted = False
        self._last_updated_values = {}

        self.setWindowTitle(track.title)
        self.setMinimumSize(620, 540)

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 25, 30, 25)
        layout.setSpacing(15)

        top = QHBoxLayout()

        self.cover = QLabel()
        self.cover.setFixedSize(180, 180)
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.load_cover()

        top.addWidget(self.cover)

        info = QVBoxLayout()

        self.title_label = QLabel(self.track.title)
        self.title_label.setObjectName("detailsTitle")
        self.title_label.setWordWrap(True)

        self.artist_label = QLabel(
            self.track.artist or "Неизвестный исполнитель"
        )
        self.artist_label.setObjectName("detailsArtist")

        info.addWidget(self.title_label)
        info.addWidget(self.artist_label)
        info.addStretch()

        top.addLayout(info)

        layout.addLayout(top)

        actions = QHBoxLayout()

        edit_button = QPushButton("Редактировать")
        edit_button.clicked.connect(self.edit_track)

        cover_button = QPushButton("Изменить обложку")
        cover_button.clicked.connect(self.change_cover)

        export_button = QPushButton("Экспортировать (.slcard)")
        export_button.clicked.connect(self.export_card)

        delete_button = QPushButton("Удалить")
        delete_button.setObjectName("deleteButton")
        delete_button.clicked.connect(self.delete_card)

        actions.addWidget(edit_button)
        actions.addWidget(cover_button)
        actions.addWidget(export_button)
        actions.addWidget(delete_button)

        layout.addLayout(actions)

        self.detail_rows = {}
        details = [
            ("bpm", "BPM", self.track.bpm),
            ("musical_key", "Тональность", self.track.musical_key),
            ("duration", "Длительность", self.format_duration(self.track.duration)),
            ("guitar_tuning", "Строй гитары", self.track.guitar_tuning),
            ("file_path", "Аудиофайл", self.track.file_path),
            ("created_at", "Дата добавления", self.track.created_at),
        ]

        for key, name, value in details:
            row = QHBoxLayout()

            label = QLabel(name)
            label.setObjectName("detailsLabel")

            content = QLabel(str(value) if value else "Не указано")
            content.setObjectName("detailsValue")
            content.setWordWrap(True)

            row.addWidget(label)
            row.addWidget(content, 1)

            layout.addLayout(row)
            self.detail_rows[key] = content

        notes_title = QLabel("Описание и заметки")
        notes_title.setObjectName("detailsLabel")

        self.notes_label = QLabel(self.track.notes or "Заметок пока нет")
        self.notes_label.setObjectName("detailsValue")
        self.notes_label.setWordWrap(True)

        layout.addWidget(notes_title)
        layout.addWidget(self.notes_label)

        layout.addStretch()

        close_button = QPushButton("Закрыть")
        close_button.clicked.connect(self.accept)

        layout.addWidget(close_button)

        self.setStyleSheet("""
            QDialog {
                background-color: #111318;
            }

            #detailsTitle {
                color: white;
                font-size: 24px;
                font-weight: bold;
            }

            #detailsArtist {
                color: #9299a8;
                font-size: 15px;
            }

            #detailsLabel {
                color: #9299a8;
                font-size: 13px;
                min-width: 135px;
            }

            #detailsValue {
                color: white;
                font-size: 14px;
            }

            QPushButton {
                background-color: #343c50;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 11px;
            }

            QPushButton:hover {
                background-color: #46516b;
            }

            #deleteButton {
                background-color: #4a1d24;
                color: #fecaca;
            }

            #deleteButton:hover {
                background-color: #6b242f;
            }
        """)

    def refresh_details(self):
        self.setWindowTitle(self.track.title)
        self.title_label.setText(self.track.title)
        self.artist_label.setText(self.track.artist or "Неизвестный исполнитель")
        self.load_cover()

        values = {
            "bpm": self.track.bpm,
            "musical_key": self.track.musical_key,
            "duration": self.format_duration(self.track.duration),
            "guitar_tuning": self.track.guitar_tuning,
            "file_path": self.track.file_path,
            "created_at": self.track.created_at,
        }
        for key, label in self.detail_rows.items():
            val = values.get(key)
            label.setText(str(val) if val else "Не указано")

        self.notes_label.setText(self.track.notes or "Заметок пока нет")

    def _reload_track_from_service(self):
        try:
            for item in get_all_tracks():
                if getattr(item, "id", None) == self.track.id:
                    self.track = item
                    return
        except Exception:
            pass

        for field, val in self._last_updated_values.items():
            setattr(self.track, field, val)

    def edit_track(self):
        dialog = TrackEditDialog(self.track, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        values = dialog.get_values()
        self._last_updated_values = values

        try:
            updated = update_track(self.track.id, **values)

            if isinstance(updated, bool):
                if not updated:
                    QMessageBox.warning(
                        self,
                        "Не обновлено",
                        "Запись трека не найдена в базе.",
                    )
                    return
                self._reload_track_from_service()
            elif updated is not None:
                self.track = updated
            else:
                for field, val in values.items():
                    setattr(self.track, field, val)

            self.refresh_details()
        except Exception as error:
            QMessageBox.critical(
                self,
                "Ошибка сохранения",
                f"Не удалось обновить карточку:\n{error}",
            )

    def delete_card(self):
        title = self.track.title or "эту карточку"
        reply = QMessageBox.question(
            self,
            "Удалить карточку",
            f"Точно удалить «{title}» из библиотеки?\nСвязанные анализы и вложения тоже удалятся.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            _remove_track(self.track.id)
            self.deleted = True
            self.accept()
        except Exception as error:
            QMessageBox.critical(
                self,
                "Ошибка удаления",
                f"Не удалось удалить карточку:\n{error}",
            )

    def load_cover(self):
        if self.track.cover_path:
            path = Path(self.track.cover_path)

            if path.exists():
                pixmap = QPixmap(str(path))

                self.cover.setPixmap(
                    pixmap.scaled(
                        180, 180,
                        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
                return

        self.cover.setText("♫")
        self.cover.setStyleSheet("""
            background-color: #292f40;
            color: #8995b5;
            font-size: 60px;
            border-radius: 8px;
        """)

    def change_cover(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Выбрать обложку",
            "",
            "Изображения (*.png *.jpg *.jpeg *.webp)",
        )

        if not path:
            return

        self._last_updated_values = {"cover_path": path}

        try:
            updated = update_track(
                self.track.id,
                cover_path=path,
            )

            if isinstance(updated, bool):
                if not updated:
                    QMessageBox.warning(
                        self,
                        "Не обновлено",
                        "Не удалось обновить обложку в базе.",
                    )
                    return
                self.track.cover_path = path
            elif updated is not None:
                self.track = updated
            else:
                self.track.cover_path = path

            self.load_cover()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Ошибка",
                f"Не удалось сохранить обложку:\n{error}",
            )

    def export_card(self):
        safe_name = "".join(
            ch if ch.isalnum() or ch in (" ", "-", "_") else "_"
            for ch in (self.track.title or "track")
        ).strip() or "track"

        default_path = str(Path.home() / "Desktop" / f"{safe_name}{CARD_EXTENSION}")
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Экспортировать карточку трека",
            default_path,
            "SoundLab Card (*.slcard)",
        )

        if not path:
            return

        try:
            saved_path = export_track_card(self.track.id, path)
            QMessageBox.information(
                self,
                "Экспорт завершён",
                f"Карточка сохранена:\n{saved_path}",
            )
        except (CardIOError, Exception) as error:
            QMessageBox.critical(
                self,
                "Ошибка экспорта",
                f"Не удалось экспортировать карточку:\n{error}",
            )

    @staticmethod
    def format_duration(duration):
        if duration is None:
            return "Не указано"

        minutes = int(duration // 60)
        seconds = int(duration % 60)

        return f"{minutes}:{seconds:02d}"


class LibraryPage(QWidget):
    def __init__(self):
        super().__init__()

        self.setup_ui()
        self.load_tracks()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(45, 40, 45, 40)
        layout.setSpacing(20)

        heading = QLabel("Музыкальная библиотека")
        heading.setObjectName("pageTitle")

        description = QLabel(
            "Твоя коллекция композиций в одном месте"
        )
        description.setObjectName("pageDescription")

        layout.addWidget(heading)
        layout.addWidget(description)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(12)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Поиск по названию или исполнителю..."
        )
        self.search_input.setFixedHeight(42)
        self.search_input.textChanged.connect(self.search)

        self.import_button = QPushButton("Импортировать .slcard")
        self.import_button.setObjectName("importButton")
        self.import_button.setFixedHeight(42)
        self.import_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.import_button.clicked.connect(self.import_card)

        toolbar.addWidget(self.search_input, 1)
        toolbar.addWidget(self.import_button)

        layout.addLayout(toolbar)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)

        self.container = QWidget()

        self.grid = QGridLayout(self.container)
        self.grid.setContentsMargins(5, 5, 5, 5)
        self.grid.setHorizontalSpacing(20)
        self.grid.setVerticalSpacing(20)

        self.scroll.setWidget(self.container)

        layout.addWidget(self.scroll)

        self.setStyleSheet("""
            #importButton {
                background-color: #343c50;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 0 18px;
                font-size: 13px;
                font-weight: bold;
            }

            #importButton:hover {
                background-color: #46516b;
            }

            #trackCard {
                background-color: #191c23;
                border: 1px solid #292d37;
                border-radius: 12px;
            }

            #trackCard:hover {
                background-color: #252a35;
                border: 1px solid #596783;
            }

            #cover {
                background-color: #292f40;
                border-radius: 8px;
                color: #8995b5;
                font-size: 65px;
            }

            #cardTitle {
                color: white;
                font-size: 15px;
                font-weight: bold;
            }

            #cardArtist {
                color: #9299a8;
                font-size: 13px;
            }

            #cardInfo {
                color: #8995b5;
                font-size: 11px;
            }
        """)

    def import_card(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Импортировать карточку трека",
            "",
            "SoundLab Card (*.slcard *.zip)",
        )

        if not path:
            return

        try:
            track = import_track_card(path)
            self.search_input.clear()
            self.load_tracks()
            QMessageBox.information(
                self,
                "Импорт завершён",
                f"Карточка добавлена в библиотеку:\n{track.title}",
            )
        except (CardIOError, Exception) as error:
            QMessageBox.critical(
                self,
                "Ошибка импорта",
                f"Не удалось импортировать карточку:\n{error}",
            )

    def load_tracks(self):
        tracks = get_all_tracks()
        self.display_tracks(tracks)

    def search(self, query):
        if query.strip():
            tracks = search_tracks(query)
        else:
            tracks = get_all_tracks()

        self.display_tracks(tracks)

    def display_tracks(self, tracks):
        while self.grid.count():
            item = self.grid.takeAt(0)

            if item.widget():
                item.widget().deleteLater()

        columns = 3

        for index, track in enumerate(tracks):
            card = TrackCard(track, self.container, on_changed=self.load_tracks)

            row = index // columns
            column = index % columns

            self.grid.addWidget(card, row, column)

        if not tracks:
            empty = QLabel("В библиотеке пока нет композиций")
            empty.setObjectName("pageDescription")
            self.grid.addWidget(empty, 0, 0)
