from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.auth.service import AuthError, auth_service


class ProfilePage(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._build_ui()
        self._refresh_state()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        title = QLabel("Профиль")
        title.setStyleSheet("font-size: 24px; font-weight: 600;")
        root.addWidget(title)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #9aa4b2;")
        root.addWidget(self.status_label)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_auth_form(mode="login"), "Вход")
        self.tabs.addTab(self._build_auth_form(mode="register"), "Регистрация")
        root.addWidget(self.tabs)

        self.session_box = QWidget()
        session_layout = QVBoxLayout(self.session_box)
        session_layout.setContentsMargins(0, 8, 0, 0)
        session_layout.setSpacing(12)

        self.user_label = QLabel("")
        self.user_label.setStyleSheet("font-size: 16px;")
        session_layout.addWidget(self.user_label)

        logout_btn = QPushButton("Выйти")
        logout_btn.clicked.connect(self._on_logout)
        btn_row = QHBoxLayout()
        btn_row.addWidget(logout_btn)
        btn_row.addStretch()
        session_layout.addLayout(btn_row)

        root.addWidget(self.session_box)
        root.addStretch()

    def _build_auth_form(self, mode: str) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        email_input = QLineEdit()
        email_input.setPlaceholderText("Email")
        password_input = QLineEdit()
        password_input.setPlaceholderText("Пароль (от 6 символов)")
        password_input.setEchoMode(QLineEdit.Password)

        feedback = QLabel("")
        feedback.setWordWrap(True)
        feedback.setAlignment(Qt.AlignLeft)

        submit_btn = QPushButton("Войти" if mode == "login" else "Зарегистрироваться")

        def on_submit() -> None:
            email = email_input.text()
            password = password_input.text()
            try:
                if mode == "login":
                    auth_service.login(email, password)
                else:
                    auth_service.register(email, password)
                password_input.clear()
                feedback.setStyleSheet("color: #4ade80;")
                feedback.setText("Успешно!")
                self._refresh_state()
            except AuthError as exc:
                feedback.setStyleSheet("color: #f87171;")
                feedback.setText(str(exc))

        submit_btn.clicked.connect(on_submit)
        password_input.returnPressed.connect(on_submit)

        layout.addWidget(email_input)
        layout.addWidget(password_input)
        layout.addWidget(submit_btn)
        layout.addWidget(feedback)
        layout.addStretch()

        if mode == "login":
            self.login_email = email_input
            self.login_password = password_input
            self.login_feedback = feedback
        else:
            self.reg_email = email_input
            self.reg_password = password_input
            self.reg_feedback = feedback
        return tab

    def _on_logout(self) -> None:
        auth_service.logout()
        self.login_feedback.clear()
        self.reg_feedback.clear()
        self._refresh_state()

    def _refresh_state(self) -> None:
        user = auth_service.get_current_user()
        if user is None:
            self.status_label.setText("Статус: не авторизован")
            self.tabs.setVisible(True)
            self.session_box.setVisible(False)
        else:
            self.status_label.setText(f"Статус: активная сессия ({user.mode})")
            self.user_label.setText(f"Вы вошли как: {user.email}")
            self.tabs.setVisible(False)
            self.session_box.setVisible(True)
