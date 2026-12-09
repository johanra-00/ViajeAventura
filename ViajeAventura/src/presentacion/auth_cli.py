
from getpass import getpass
from typing import Optional
from src.negocio.auth_service import AuthService
from src.negocio.models import UserAccount
from src.seguridad.input_sanitizer import InputSanitizer


REGISTRATION_CANCELLED_MESSAGE = "Registro cancelado."


class AuthCLI:
    def __init__(self, auth_service: AuthService) -> None:
        self.auth_service = auth_service

    def prompt_access(self) -> Optional[UserAccount]:
        while True:
            print("\n=== VIAJES AVENTURA CHILE - ACCESO AL SISTEMA ===")
            print("1. Iniciar sesión (con Correo o RUT chileno)")
            print("2. Registrarse como cliente")
            print("0. Salir")

            try:
                option = InputSanitizer.sanitize_menu_option(
                    input("Seleccione una opción: "), ("0", "1", "2")
                )

                if option == "1":
                    return self._handle_login()

                if option == "2":
                    return self._handle_register()

                return None

            except ValueError as err:
                print(f"[Error de validación] {err}")
            except Exception as err:
                print(f"[Error inesperado] {err}")

    def _handle_login(self) -> UserAccount:
        identifier = InputSanitizer.sanitize_login_identifier(
            input("Correo electrónico o RUT chileno (ej: cliente@correo.cl o 12.345.678-5): ")
        )

        password = InputSanitizer.sanitize_password_input(
            getpass("Contraseña: ")
        )

        user = self.auth_service.login(identifier, password)
        display_name = user.full_name or user.email

        print(
            f"Bienvenido/a, {display_name} | RUT: {user.rut or 'N/A'} ({user.role})."
        )

        return user

    def _handle_register(self) -> Optional[UserAccount]:
        print("\n--- Registro de Nuevo Cliente ---")
        print("Escriba 0 en cualquier momento para cancelar el registro.")

        full_name = self._prompt_registration_name()
        if full_name is None:
            return None

        rut = self._prompt_registration_rut()
        if rut is None:
            return None

        clean_email = self._prompt_registration_email()
        if clean_email is None:
            return None

        password = self._prompt_registration_password()
        if password is None:
            return None

        user = self.auth_service.register_user(
            email=clean_email,
            plain_password=password,
            role="CLIENT",
            full_name=full_name,
            rut=rut,
        )

        print(
            f"Cuenta creada exitosamente para {user.full_name} (RUT: {user.rut})."
        )
        return user

    @staticmethod
    def _prompt_registration_name() -> Optional[str]:
        while True:
            try:
                raw_name = input(
                    "Nombre y apellido (ej: Javiera Soto): "
                )
                if raw_name.strip() == "0":
                    print(REGISTRATION_CANCELLED_MESSAGE)
                    return None
                return InputSanitizer.sanitize_person_name(raw_name)
            except ValueError as err:
                print(f"[Error de validación] {err}")

    @staticmethod
    def _prompt_registration_rut() -> Optional[str]:
        while True:
            try:
                raw_rut = input("RUT chileno (ej: 12.345.678-5): ")
                if raw_rut.strip() == "0":
                    print(REGISTRATION_CANCELLED_MESSAGE)
                    return None
                return InputSanitizer.sanitize_rut(raw_rut)
            except ValueError as err:
                print(f"[Error de validación] {err}")

    @staticmethod
    def _prompt_registration_email() -> Optional[str]:
        while True:
            try:
                raw_email = input(
                    "Correo electrónico (ej: javiera.soto@correo.cl): "
                )
                if raw_email.strip() == "0":
                    print(REGISTRATION_CANCELLED_MESSAGE)
                    return None
                return InputSanitizer.sanitize_email(raw_email)
            except ValueError as err:
                print(f"[Error de validación] {err}")

    @staticmethod
    def _prompt_registration_password() -> Optional[str]:
        while True:
            try:
                raw_password = getpass(
                    "Contraseña (mín. 8 caracteres, mayúscula, minúscula y número): "
                )
                if raw_password.strip() == "0":
                    print(REGISTRATION_CANCELLED_MESSAGE)
                    return None
                password = InputSanitizer.sanitize_password_input(
                    raw_password
                )
                raw_confirm = getpass("Confirme su contraseña: ")
                if raw_confirm.strip() == "0":
                    print(REGISTRATION_CANCELLED_MESSAGE)
                    return None
                confirm_password = InputSanitizer.sanitize_password_input(
                    raw_confirm
                )
                if password != confirm_password:
                    print("[Error de validación] Las contraseñas no coinciden.")
                    continue
                return password
            except ValueError as err:
                print(f"[Error de validación] {err}")
