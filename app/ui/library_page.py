from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QScrollArea,
    QGridLayout, QFrame, QDialog,
    QPushButton, QFileDialog, QMessageBox
)

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap

from app.library.service import (
    get_all_tracks,
    search_tracks,
    update_track
)


class TrackCard(QFrame):
    def __init__(self, track, parent=None):
        super().__init__(parent)

        self.track = track
        self.setObjectName("trackCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedWidth(220)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 15)
        layout.setSpacing(9)

        # Обложка
        self.cover = QLabel()
        self.cover.setFixedSize(194, 194)
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover.setObjectName("cover")

        self.load_cover()

        layout.addWidget(self.cover)

        # Название
        title = QLabel(track.title)
        title.setObjectName("cardTitle")
        title.setWordWrap(True)

        layout.addWidget(title)

        # Исполнитель
        artist = QLabel(track.artist or "Неизвестный исполнитель")
        artist.setObjectName("cardArtist")

        layout.addWidget(artist)

        # BPM и тональность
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
                        Qt.TransformationMode.SmoothTransformation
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

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            dialog = TrackDetailsDialog(self.track, self)
            dialog.exec()

            if self.parent():
                self.parent().parent().load_tracks()

        super().mousePressEvent(event)


class TrackDetailsDialog(QDialog):
    def __init__(self, track, parent=None):
        super().__init__(parent)

        self.track = track

        self.setWindowTitle(track.title)
        self.setMinimumSize(600, 500)

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 25, 30, 25)
        layout.setSpacing(15)

        top = QHBoxLayout()

        # Обложка
        self.cover = QLabel()
        self.cover.setFixedSize(180, 180)
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.load_cover()

        top.addWidget(self.cover)

        # Основная информация
        info = QVBoxLayout()

        title = QLabel(self.track.title)
        title.setObjectName("detailsTitle")
        title.setWordWrap(True)

        artist = QLabel(
            self.track.artist or "Неизвестный исполнитель"
        )
        artist.setObjectName("detailsArtist")

        info.addWidget(title)
        info.addWidget(artist)
        info.addStretch()

        top.addLayout(info)

        layout.addLayout(top)

        # Кнопка смены обложки
        cover_button = QPushButton("Изменить обложку")
        cover_button.clicked.connect(self.change_cover)

        layout.addWidget(cover_button)

        # Подробная информация
        details = [
            ("BPM", self.track.bpm),
            ("Тональность", self.track.musical_key),
            ("Длительность", self.format_duration(self.track.duration)),
            ("Строй гитары", self.track.guitar_tuning),
            ("Аудиофайл", self.track.file_path),
            ("Дата добавления", self.track.created_at),
        ]

        for name, value in details:
            row = QHBoxLayout()

            label = QLabel(name)
            label.setObjectName("detailsLabel")

            content = QLabel(str(value) if value else "Не указано")
            content.setObjectName("detailsValue")
            content.setWordWrap(True)

            row.addWidget(label)
            row.addWidget(content, 1)

            layout.addLayout(row)

        # Заметки
        notes_title = QLabel("Заметки")
        notes_title.setObjectName("detailsLabel")

        notes = QLabel(self.track.notes or "Заметок пока нет")
        notes.setObjectName("detailsValue")
        notes.setWordWrap(True)

        layout.addWidget(notes_title)
        layout.addWidget(notes)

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
                min-width: 130px;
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
        """)

    def load_cover(self):
        if self.track.cover_path:
            path = Path(self.track.cover_path)

            if path.exists():
                pixmap = QPixmap(str(path))

                self.cover.setPixmap(
                    pixmap.scaled(
                        180, 180,
                        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                        Qt.TransformationMode.SmoothTransformation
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
            "Изображения (*.png *.jpg *.jpeg *.webp)"
        )

        if not path:
            return

        try:
            update_track(
                self.track.id,
                cover_path=path
            )

            self.track.cover_path = path
            self.load_cover()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Ошибка",
                f"Не удалось сохранить обложку:\n{error}"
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

        # Поиск
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Поиск по названию или исполнителю..."
        )
        self.search_input.setFixedHeight(42)
        self.search_input.textChanged.connect(self.search)

        layout.addWidget(self.search_input)

        # Область с карточками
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
            card = TrackCard(track, self.container)

            row = index // columns
            column = index % columns

            self.grid.addWidget(card, row, column)

        if not tracks:
            empty = QLabel("В библиотеке пока нет композиций")
            empty.setObjectName("pageDescription")
            self.grid.addWidget(empty, 0, 0)