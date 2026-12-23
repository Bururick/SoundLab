import sys

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QHBoxLayout, QVBoxLayout, QLabel,
    QPushButton, QFrame, QStackedWidget
)
from PySide6.QtCore import Qt


from app.ui.library_page import LibraryPage


class SoundLab(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("SoundLab")
        self.setMinimumSize(1100, 700)
        self.resize(1250, 800)

        self.pages = QStackedWidget()
        self.buttons = []

        central = QWidget()
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        sidebar = self.create_sidebar()

        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.pages)

        self.setCentralWidget(central)

        self.add_page("Главная", "Добро пожаловать в SoundLab")
        self.add_page("Анализатор", "Анализируй свои аудиозаписи")
        self.pages.addWidget(LibraryPage())
        self.add_page("Инструменты", "Инструменты для гитариста")
        self.add_page("Профиль", "Настройки и аккаунт")

        self.apply_styles()
        self.switch_page(0)

    def create_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(240)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(20, 25, 20, 20)
        layout.setSpacing(12)

        logo = QLabel("SoundLab")
        logo.setObjectName("logo")
        layout.addWidget(logo)

        subtitle = QLabel("MUSIC WORKSPACE")
        subtitle.setObjectName("subtitle")
        layout.addWidget(subtitle)

        layout.addSpacing(35)

        sections = [
            "Главная",
            "Анализатор",
            "Библиотека",
            "Инструменты",
            "Профиль"
        ]

        for index, name in enumerate(sections):
            button = QPushButton(name)
            button.setObjectName("navButton")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(
                lambda checked=False, i=index: self.switch_page(i)
            )

            layout.addWidget(button)
            self.buttons.append(button)

        layout.addStretch()

        version = QLabel("SoundLab • v0.1.0")
        version.setObjectName("version")
        layout.addWidget(version)

        return sidebar

    def add_page(self, title, description):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(45, 40, 45, 40)
        layout.setSpacing(15)

        heading = QLabel(title)
        heading.setObjectName("pageTitle")

        text = QLabel(description)
        text.setObjectName("pageDescription")

        layout.addWidget(heading)
        layout.addWidget(text)
        layout.addStretch()

        self.pages.addWidget(page)

    def switch_page(self, index):
        self.pages.setCurrentIndex(index)

        for i, button in enumerate(self.buttons):
            button.setProperty("active", i == index)
            button.style().unpolish(button)
            button.style().polish(button)

    def apply_styles(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #111318;
            }

            #sidebar {
                background-color: #191c23;
                border-right: 1px solid #292d37;
            }

            #logo {
                color: white;
                font-size: 27px;
                font-weight: bold;
            }

            #subtitle {
                color: #777e8d;
                font-size: 10px;
            }

            #navButton {
                color: #a4a9b5;
                background-color: transparent;
                border: none;
                border-radius: 8px;
                padding: 13px;
                text-align: left;
                font-size: 14px;
            }

            #navButton:hover {
                background-color: #252a35;
                color: white;
            }

            #navButton[active="true"] {
                background-color: #343c50;
                color: white;
                font-weight: bold;
            }

            #pageTitle {
                color: white;
                font-size: 30px;
                font-weight: bold;
            }

            #pageDescription {
                color: #9299a8;
                font-size: 15px;
            }

            #version {
                color: #626978;
                font-size: 11px;
            }
        """)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SoundLab()
    window.show()
    sys.exit(app.exec())