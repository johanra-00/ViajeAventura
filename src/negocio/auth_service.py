
import os
import sqlite3

from src.negocio.models import UserAccount
from src.persistencia.user_dao import UserDAO
from src.seguridad.input_sanitizer import InputSanitizer


def _is_integrity_error(exc: Exception) -> bool:
    return (
        isinstance(exc, sqlite3.IntegrityError)
        or type(exc).__name__ == "IntegrityError"
    )


class AuthService:
    DEFAULT_ADMIN_EMAIL = "gerencia@viajesaventura.cl"
    DEFAULT_ADMIN_PASSWORD = os.getenv("DEFAULT_ADMIN_PASSWORD")
    DEFAULT_ADMIN_NAME = "Gerencia Viajes Aventura"
    DEFAULT_ADMIN_RUT = "76.543.210-3"

    def __init__(self, user_dao: UserDAO) -> None:
        self.user_dao = user_dao

    def register_user(
        self,
        email: str,
        plain_password: str,
        role: str = "CLIENT",
        full_name: str = "",
        rut: str = "",
    ) -> UserAccount:

        user = UserAccount.register(
            email=email,
            plain_password=plain_password,
            role=role,
            full_name=full_name,
            rut=rut,
        )

        user.validate_credentials()

        if user.rut and self.user_dao.get_by_rut(user.rut):
            raise ValueError(f"El RUT {user.rut} ya se encuentra registrado.")

        try:
            return self.user_dao.create(user)
        except Exception as exc:
            if not _is_integrity_error(exc):
                raise

            raise ValueError(
                "El correo electrónico o RUT ya está registrado."
            ) from exc

    def login(self, identifier: str, plain_password: str) -> UserAccount:
        clean_id = InputSanitizer.sanitize_login_identifier(identifier)
        InputSanitizer.sanitize_password_input(plain_password)

        user = (
            self.user_dao.get_by_email(clean_id)
            if "@" in clean_id
            else self.user_dao.get_by_rut(clean_id)
        )

        if not user or not user.authenticate(plain_password):
            raise ValueError("Credenciales incorrectas.")

        return user

    def ensure_default_admin(self) -> None:
        admin = self.user_dao.get_by_email(self.DEFAULT_ADMIN_EMAIL)

        if admin:
            self.user_dao.update_admin_details(
                email=self.DEFAULT_ADMIN_EMAIL,
                full_name=self.DEFAULT_ADMIN_NAME,
                rut=self.DEFAULT_ADMIN_RUT,
            )
            return

        if not self.DEFAULT_ADMIN_PASSWORD:
            raise RuntimeError(
                "Debe configurar la variable de entorno DEFAULT_ADMIN_PASSWORD."
            )

        admin = UserAccount.register(
            email=self.DEFAULT_ADMIN_EMAIL,
            plain_password=self.DEFAULT_ADMIN_PASSWORD,
            role="ADMIN",
            full_name=self.DEFAULT_ADMIN_NAME,
            rut=self.DEFAULT_ADMIN_RUT,
        )

        self.user_dao.create(admin)
