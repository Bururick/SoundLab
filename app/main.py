import os
import sys
from pathlib import Path as _Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)


def _configure_qt_plugin_paths() -> None:
    try:
        import PySide6

        base = _Path(PySide6.__file__).resolve().parent
        candidates = [
            base / "Qt6" / "plugins",
            base / "Qt" / "plugins",
            base / "plugins",
        ]
        for plugins_dir in candidates:
            platforms_dir = plugins_dir / "platforms"
            if (platforms_dir / "libqcocoa.dylib").exists():
                os.environ.setdefault("QT_PLUGIN_PATH", str(plugins_dir))
                return
    except Exception:
        pass


class SoundLab(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SoundLab")
        self.resize(1200, 760)

        from app.database.connection import create_tables
        from app.ui.analyzer_page import AnalyzerPage
        from app.ui.library_page import LibraryPage
        from app.ui.metronome_page import MetronomePage
        from app.ui.profile_page import ProfilePage
        from app.ui.tuner_page import TunerPage

        create_tables()

        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setFixedWidth(220)
        sidebar.setStyleSheet("background-color: #12151b; border-right: 1px solid #242936;")
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(16, 24, 16, 16)
        side_layout.setSpacing(12)

        brand = QLabel("SoundLab")
        brand.setStyleSheet("color: white; font-size: 22px; font-weight: bold;")
        subtitle = QLabel("MUSIC WORKSPACE")
        subtitle.setStyleSheet("color: #7d8596; font-size: 10px; letter-spacing: 1px;")
        side_layout.addWidget(brand)
        side_layout.addWidget(subtitle)

        self.nav = QListWidget()
        self.nav.setStyleSheet(
            """
            QListWidget {
                background: transparent;
                border: none;
                color: #c5ccd9;
                font-size: 14px;
            }
            QListWidget::item {
                padding: 10px 12px;
                border-radius: 8px;
                margin-bottom: 4px;
            }
            QListWidget::item:selected {
                background-color: #262c3a;
                color: white;
                font-weight: bold;
            }
            """
        )
        side_layout.addWidget(self.nav)
        side_layout.addStretch()

        footer = QLabel("SoundLab · v0.3.0")
        footer.setStyleSheet("color: #6b7280; font-size: 11px;")
        side_layout.addWidget(footer)

        self.stack = QStackedWidget()

        home_page = QWidget()
        home_layout = QVBoxLayout(home_page)
        home_layout.setContentsMargins(45, 40, 45, 40)
        home_title = QLabel("Главная")
        home_title.setStyleSheet("color: white; font-size: 28px; font-weight: bold;")
        home_desc = QLabel("Выбери раздел слева: Анализатор, Библиотека, Тюнер, Метроном или Профиль.")
        home_desc.setStyleSheet("color: #9299a8; font-size: 14px;")
        home_layout.addWidget(home_title)
        home_layout.addWidget(home_desc)
        home_layout.addStretch()

        self.analyzer_page = AnalyzerPage()
        self.library_page = LibraryPage()
        self.tuner_page = TunerPage()
        self.metronome_page = MetronomePage()
        self.profile_page = ProfilePage()

        pages = [
            ("Главная", home_page),
            ("Анализатор", self.analyzer_page),
            ("Библиотека", self.library_page),
            ("Тюнер", self.tuner_page),
            ("Метроном", self.metronome_page),
            ("Профиль", self.profile_page),
        ]
        for title, widget in pages:
            self.nav.addItem(title)
            self.stack.addWidget(widget)

        self.nav.currentRowChanged.connect(self._on_nav_changed)
        self.nav.setCurrentRow(0)

        root_layout.addWidget(sidebar)
        root_layout.addWidget(self.stack, 1)
        self.setCentralWidget(root)
        self.setStyleSheet("QMainWindow { background-color: #111318; color: white; }")

    def _on_nav_changed(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        current = self.stack.currentWidget()
        if current is self.analyzer_page and hasattr(self.analyzer_page, "reload_tracks"):
            self.analyzer_page.reload_tracks()
        elif current is self.library_page and hasattr(self.library_page, "load_tracks"):
            self.library_page.load_tracks()


def main() -> int:
    _configure_qt_plugin_paths()
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts, False)
    app = QApplication(sys.argv)

    window = SoundLab()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
