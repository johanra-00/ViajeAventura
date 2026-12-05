from getpass import getpass
from typing import Optional
from src.negocio.auth_service import AuthService
from src.negocio.models import UserAccount
from src.seguridad.input_sanitizer import InputSanitizer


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
        password = InputSanitizer.sanitize_password_input(getpass("Contraseña: "))
        user = self.auth_service.login(identifier, password)
        display_name = user.full_name or user.email
        print(f"Bienvenido/a, {display_name} | RUT: {user.rut or 'N/A'} ({user.role}).")
        return user

    def _handle_register(self) -> UserAccount:
        print("\n--- Registro de Nuevo Cliente ---")
        full_name = InputSanitizer.sanitize_person_name(
            input("Nombre y apellido (ej: Javiera Soto): ")
        )
        rut = InputSanitizer.sanitize_rut(
            input("RUT chileno (ej: 12.345.678-5): ")
        )
        clean_email = InputSanitizer.sanitize_email(
            input("Correo electrónico (ej: javiera.soto@correo.cl): ")
        )
        password = InputSanitizer.sanitize_password_input(
            getpass("Contraseña (mín. 8 caracteres, mayúscula, minúscula y número): ")
        )
        confirm_password = InputSanitizer.sanitize_password_input(
            getpass("Confirme su contraseña: ")
        )
        if password != confirm_password:
            raise ValueError("Las contraseñas ingresadas no coinciden.")

        user = self.auth_service.register_user(
            email=clean_email,
            plain_password=password,
            role="CLIENT",
            full_name=full_name,
            rut=rut,
        )
        print(f"Cuenta creada exitosamente para {user.full_name} (RUT: {user.rut}).")
        return user