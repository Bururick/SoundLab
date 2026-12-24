import json
import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

SESSION_FILE = Path("data/session.json")


class AuthError(Exception):
    """Ошибка регистрации или авторизации."""


@dataclass
class UserSession:
    email: str
    mode: str  # "supabase" | "local"


class AuthService:
    def __init__(self) -> None:
        self.url = os.getenv("SUPABASE_URL", "").strip()
        self.anon_key = os.getenv("SUPABASE_ANON_KEY", "").strip()
        self._current_user: UserSession | None = None
        self._local_users: dict[str, str] = {}
        self._client = None

        if self.url and self.anon_key:
            try:
                from supabase import create_client

                self._client = create_client(self.url, self.anon_key)
            except Exception:
                self._client = None

        self._restore_session()

    def _save_session(self, email: str, mode: str, access_token: str = "", refresh_token: str = "") -> None:
        SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "email": email,
            "mode": mode,
            "access_token": access_token,
            "refresh_token": refresh_token,
        }
        SESSION_FILE.write_text(json.dumps(payload), encoding="utf-8")

    def _clear_session_file(self) -> None:
        if SESSION_FILE.exists():
            SESSION_FILE.unlink()

    def _restore_session(self) -> None:
        if not SESSION_FILE.exists():
            return
        try:
            data = json.loads(SESSION_FILE.read_text(encoding="utf-8"))
            email = data.get("email", "")
            mode = data.get("mode", "local")
            access_token = data.get("access_token", "")
            refresh_token = data.get("refresh_token", "")

            if mode == "supabase" and self._client is not None and access_token and refresh_token:
                res = self._client.auth.set_session(access_token, refresh_token)
                if getattr(res, "user", None) is not None:
                    self._current_user = UserSession(email=res.user.email or email, mode="supabase")
                    return
                self._clear_session_file()
                return

            if email:
                self._current_user = UserSession(email=email, mode=mode)
        except Exception:
            self._clear_session_file()

    @staticmethod
    def _validate_credentials(email: str, password: str) -> tuple[str, str]:
        clean_email = (email or "").strip().lower()
        if "@" not in clean_email or "." not in clean_email.split("@")[-1]:
            raise AuthError("Введите корректный email")
        if not password or len(password) < 6:
            raise AuthError("Пароль должен быть не короче 6 символов")
        return clean_email, password

    def register(self, email: str, password: str) -> UserSession:
        clean_email, password = self._validate_credentials(email, password)

        if self._client is not None:
            try:
                res = self._client.auth.sign_up({"email": clean_email, "password": password})
                if getattr(res, "user", None) is None:
                    raise AuthError("Не удалось зарегистрировать пользователя")
                session = getattr(res, "session", None)
                if session is not None:
                    self._save_session(
                        clean_email,
                        "supabase",
                        getattr(session, "access_token", ""),
                        getattr(session, "refresh_token", ""),
                    )
                self._current_user = UserSession(email=clean_email, mode="supabase")
                return self._current_user
            except AuthError:
                raise
            except Exception as exc:
                raise AuthError(f"Ошибка регистрации Supabase: {exc}") from exc

        if clean_email in self._local_users:
            raise AuthError("Пользователь с таким email уже существует")
        self._local_users[clean_email] = password
        self._save_session(clean_email, "local")
        self._current_user = UserSession(email=clean_email, mode="local")
        return self._current_user

    def login(self, email: str, password: str) -> UserSession:
        clean_email, password = self._validate_credentials(email, password)

        if self._client is not None:
            try:
                res = self._client.auth.sign_in_with_password(
                    {"email": clean_email, "password": password}
                )
                if getattr(res, "user", None) is None:
                    raise AuthError("Неверный email или пароль")
                session = getattr(res, "session", None)
                if session is not None:
                    self._save_session(
                        clean_email,
                        "supabase",
                        getattr(session, "access_token", ""),
                        getattr(session, "refresh_token", ""),
                    )
                self._current_user = UserSession(email=clean_email, mode="supabase")
                return self._current_user
            except AuthError:
                raise
            except Exception as exc:
                raise AuthError(f"Ошибка входа Supabase: {exc}") from exc

        if self._local_users.get(clean_email) != password:
            raise AuthError("Неверный email или пароль")
        self._save_session(clean_email, "local")
        self._current_user = UserSession(email=clean_email, mode="local")
        return self._current_user

    def logout(self) -> None:
        if self._client is not None:
            try:
                self._client.auth.sign_out()
            except Exception:
                pass
        self._clear_session_file()
        self._current_user = None

    def get_current_user(self) -> UserSession | None:
        return self._current_user


auth_service = AuthService()
