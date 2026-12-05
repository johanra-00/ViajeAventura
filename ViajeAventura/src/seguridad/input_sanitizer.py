from datetime import datetime
import re


class InputSanitizer:
    _FORBIDDEN_TOKENS = ("--", "/*", "*/", ";", "|", "<", ">", "'", '"', "\\", "$", "{", "}", "=")
    _EMAIL_REGEX = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")
    _TEXT_REGEX = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9\s.,()\-:/]+$")
    _PERSON_NAME_REGEX = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s'-]+$")

    @classmethod
    def _reject_dangerous_input(cls, value: str, field_name: str) -> None:
        if any(ord(ch) < 32 for ch in value):
            raise ValueError(f"El campo '{field_name}' contiene caracteres de control no permitidos.")
        for token in cls._FORBIDDEN_TOKENS:
            if token in value:
                raise ValueError(f"El campo '{field_name}' contiene secuencias no permitidas ({token}).")

    @classmethod
    def sanitize_menu_option(cls, raw_option: str, allowed_options: tuple[str, ...]) -> str:
        if not isinstance(raw_option, str):
            raise ValueError("Opción inválida.")
        cleaned = raw_option.strip()
        cls._reject_dangerous_input(cleaned, "opción")
        if cleaned not in allowed_options:
            raise ValueError("Opción inválida. Seleccione una alternativa del menú.")
        return cleaned

    @classmethod
    def sanitize_password_input(cls, raw_password: str) -> str:
        if not isinstance(raw_password, str) or not raw_password:
            raise ValueError("Debe ingresar una contraseña.")
        if "\x00" in raw_password or any(ord(ch) < 32 for ch in raw_password):
            raise ValueError("La contraseña contiene caracteres de control no permitidos.")
        return raw_password

    @classmethod
    def sanitize_email(cls, raw_email: str) -> str:
        if not isinstance(raw_email, str):
            raise ValueError("El correo electrónico debe ser texto.")
        cleaned = raw_email.strip().lower()
        if not cleaned or len(cleaned) > 150:
            raise ValueError("Ingrese un correo electrónico válido (máx. 150 caracteres).")
        cls._reject_dangerous_input(cleaned, "correo electrónico")
        if not cls._EMAIL_REGEX.fullmatch(cleaned):
            raise ValueError("Formato de correo inválido (ej: nombre@correo.cl).")
        return cleaned

    @classmethod
    def sanitize_login_identifier(cls, raw_identifier: str) -> str:
        """Acepta y sanitiza correo electrónico o RUT chileno para iniciar sesión."""
        if not isinstance(raw_identifier, str) or not raw_identifier.strip():
            raise ValueError("Debe ingresar su correo electrónico o RUT chileno.")
        cleaned = raw_identifier.strip()
        cls._reject_dangerous_input(cleaned, "usuario")
        if "@" in cleaned:
            return cls.sanitize_email(cleaned)
        return cls.sanitize_rut(cleaned)

    @classmethod
    def sanitize_text(
        cls,
        raw_text: str,
        field_name: str = "texto",
        min_len: int = 2,
        max_len: int = 120,
    ) -> str:
        if not isinstance(raw_text, str):
            raise ValueError(f"El campo '{field_name}' debe ser texto.")
        cleaned = " ".join(raw_text.strip().split())
        if len(cleaned) < min_len or len(cleaned) > max_len:
            raise ValueError(
                f"El campo '{field_name}' debe tener entre {min_len} y {max_len} caracteres."
            )
        cls._reject_dangerous_input(cleaned, field_name)
        if not cls._TEXT_REGEX.fullmatch(cleaned):
            raise ValueError(f"El campo '{field_name}' contiene caracteres inválidos.")
        return cleaned

    @classmethod
    def sanitize_person_name(cls, raw_name: str, field_name: str = "nombre completo") -> str:
        if not isinstance(raw_name, str):
            raise ValueError(f"El campo '{field_name}' debe ser texto.")
        cleaned = " ".join(raw_name.strip().split())
        if len(cleaned) < 4 or len(cleaned) > 120:
            raise ValueError("Ingrese nombre y apellido (entre 4 y 120 caracteres).")
        cls._reject_dangerous_input(cleaned, field_name)
        if not cls._PERSON_NAME_REGEX.fullmatch(cleaned) or len(cleaned.split()) < 2:
            raise ValueError("Ingrese nombre y apellido válidos solo con letras (ej: Javiera Soto).")
        return cleaned.title()

    @classmethod
    def sanitize_rut(cls, raw_rut: str) -> str:
        """Valida formato y dígito verificador Módulo 11 de un RUT chileno."""
        if not isinstance(raw_rut, str):
            raise ValueError("El RUT debe ser texto.")
        cleaned = raw_rut.strip().upper()
        cls._reject_dangerous_input(cleaned, "RUT")
        compact = cleaned.replace(".", "").replace("-", "").replace(" ", "")
        if not re.fullmatch(r"\d{7,8}[0-9K]", compact):
            raise ValueError("Formato de RUT inválido. Use formato chileno (ej: 12.345.678-5).")

        body, dv = compact[:-1], compact[-1]
        factors = (2, 3, 4, 5, 6, 7)
        total = sum(int(digit) * factors[i % 6] for i, digit in enumerate(reversed(body)))
        remainder = 11 - (total % 11)
        if remainder == 11:
            expected_dv = "0"
        elif remainder == 10:
            expected_dv = "K"
        else:
            expected_dv = str(remainder)

        if dv != expected_dv:
            raise ValueError("El dígito verificador del RUT chileno no es válido.")

        formatted_body = f"{int(body):,}".replace(",", ".")
        return f"{formatted_body}-{dv}"

    @classmethod
    def sanitize_chilean_date(cls, raw_date: str, field_name: str = "fecha") -> str:
        """Valida fecha chilena DD-MM-AAAA y la retorna en ISO AAAA-MM-DD para la BD."""
        if not isinstance(raw_date, str):
            raise ValueError(f"La {field_name} debe ser texto.")
        cleaned = raw_date.strip().replace("/", "-")
        cls._reject_dangerous_input(cleaned, field_name)
        if not re.fullmatch(r"\d{2}-\d{2}-\d{4}", cleaned):
            raise ValueError(f"Formato inválido para {field_name}. Use DD-MM-AAAA (ej: 18-09-2026).")
        try:
            parsed = datetime.strptime(cleaned, "%d-%m-%Y")
        except ValueError as exc:
            raise ValueError(f"La {field_name} ingresada no existe en el calendario.") from exc
        return parsed.strftime("%Y-%m-%d")

    @classmethod
    def sanitize_clp_amount(
        cls, raw_amount: str, field_name: str = "monto", allow_zero: bool = False
    ) -> float:
        """Valida montos enteros en pesos chilenos (ej: 150000 o 150.000)."""
        if not isinstance(raw_amount, str):
            raise ValueError(f"El {field_name} debe ser texto.")
        cleaned = raw_amount.strip().replace("CLP", "").replace("clp", "").strip()
        if cleaned.startswith("$"):
            cleaned = cleaned[1:].strip()
        cls._reject_dangerous_input(cleaned, field_name)
        normalized = cleaned.replace(".", "").replace(" ", "")
        if not re.fullmatch(r"\d+", normalized):
            raise ValueError(
                f"El {field_name} debe ser un entero en pesos chilenos (ej: 180000 o 180.000)."
            )
        value = int(normalized)
        if allow_zero and value < 0:
            raise ValueError(f"El {field_name} no puede ser negativo.")
        if not allow_zero and value <= 0:
            raise ValueError(f"El {field_name} debe ser mayor a $0 CLP.")
        return float(value)

    @classmethod
    def sanitize_positive_int(
        cls, raw_value: str, field_name: str = "número", max_value: int = 100_000
    ) -> int:
        if not isinstance(raw_value, str):
            raise ValueError(f"El campo '{field_name}' debe ser texto.")
        cleaned = raw_value.strip()
        cls._reject_dangerous_input(cleaned, field_name)
        if not re.fullmatch(r"\d+", cleaned):
            raise ValueError(f"El campo '{field_name}' debe ser un número entero positivo.")
        number = int(cleaned)
        if number < 1 or number > max_value:
            raise ValueError(f"El campo '{field_name}' debe estar entre 1 y {max_value}.")
        return number

    @classmethod
    def sanitize_stage_status(cls, raw_status: str) -> str:
        if not isinstance(raw_status, str):
            raise ValueError("Estado inválido.")
        cleaned = raw_status.strip().upper()
        cls._reject_dangerous_input(cleaned, "estado")
        mapping = {
            "1": "PENDING",
            "PENDING": "PENDING",
            "PENDIENTE": "PENDING",
            "2": "IN_PROGRESS",
            "IN_PROGRESS": "IN_PROGRESS",
            "EN CURSO": "IN_PROGRESS",
            "EN_CURSO": "IN_PROGRESS",
            "3": "COMPLETED",
            "COMPLETED": "COMPLETED",
            "COMPLETADO": "COMPLETED",
        }
        if cleaned not in mapping:
            raise ValueError("Estado inválido. Use 1 (Pendiente), 2 (En curso) o 3 (Completado).")
        return mapping[cleaned]

    @staticmethod
    def format_clp(amount: float) -> str:
        return f"${int(round(amount)):,} CLP".replace(",", ".")

    @staticmethod
    def format_date_cl(iso_date: str) -> str:
        try:
            return datetime.strptime(str(iso_date)[:10], "%Y-%m-%d").strftime("%d-%m-%Y")
        except ValueError:
            return str(iso_date)

    # Alias de compatibilidad
    sanitize_document_id = sanitize_rut
    sanitize_float = sanitize_clp_amount
    sanitize_date = sanitize_chilean_date