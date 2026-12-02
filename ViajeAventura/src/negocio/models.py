from dataclasses import dataclass, field
import hashlib
import hmac
import re
import secrets
from typing import Optional
from src.seguridad.input_sanitizer import InputSanitizer


@dataclass
class UserAccount:
    email: str
    password_hash: str
    role: str = "CLIENT"
    full_name: str = ""
    rut: str = ""
    id: Optional[int] = None

    _ITERATIONS = 600_000

    @classmethod
    def register(
        cls,
        email: str,
        plain_password: str,
        role: str = "CLIENT",
        full_name: str = "",
        rut: str = "",
    ) -> "UserAccount":
        clean_email = InputSanitizer.sanitize_email(email)
        clean_role = role.strip().upper()
        if clean_role not in ("ADMIN", "CLIENT"):
            raise ValueError("Rol de usuario inválido.")

        clean_name = (
            InputSanitizer.sanitize_person_name(full_name)
            if full_name.strip()
            else "Usuario Viajes Aventura"
        )
        clean_rut = InputSanitizer.sanitize_rut(rut) if rut.strip() else ""

        cls._validate_password_strength(plain_password)
        hashed = cls._hash_password(plain_password)
        return cls(
            email=clean_email,
            password_hash=hashed,
            role=clean_role,
            full_name=clean_name,
            rut=clean_rut,
        )

    def validate_credentials(self) -> None:
        InputSanitizer.sanitize_email(self.email)
        if self.rut:
            InputSanitizer.sanitize_rut(self.rut)
        if not self.password_hash or not self.password_hash.startswith("pbkdf2_sha256$"):
            raise ValueError("Formato de hash de contraseña inválido.")

    def authenticate(self, plain_password: str) -> bool:
        if not plain_password or not self.password_hash.startswith("pbkdf2_sha256$"):
            return False
        try:
            _, iter_str, salt_hex, expected_hash_hex = self.password_hash.split("$", 3)
            iterations = int(iter_str)
            salt = bytes.fromhex(salt_hex)
            candidate_hash = hashlib.pbkdf2_hmac(
                "sha256", plain_password.encode("utf-8"), salt, iterations
            ).hex()
            return hmac.compare_digest(candidate_hash, expected_hash_hex)
        except (ValueError, TypeError):
            return False

    @staticmethod
    def _validate_password_strength(plain_password: str) -> None:
        InputSanitizer.sanitize_password_input(plain_password)
        if len(plain_password) < 8 or len(plain_password) > 128:
            raise ValueError("La contraseña debe tener entre 8 y 128 caracteres.")
        if not re.search(r"[A-Z]", plain_password):
            raise ValueError("La contraseña debe incluir al menos una letra mayúscula.")
        if not re.search(r"[a-z]", plain_password):
            raise ValueError("La contraseña debe incluir al menos una letra minúscula.")
        if not re.search(r"\d", plain_password):
            raise ValueError("La contraseña debe incluir al menos un número.")

    @classmethod
    def _hash_password(cls, plain_password: str) -> str:
        salt = secrets.token_bytes(16)
        dk = hashlib.pbkdf2_hmac(
            "sha256", plain_password.encode("utf-8"), salt, cls._ITERATIONS
        )
        return f"pbkdf2_sha256${cls._ITERATIONS}${salt.hex()}${dk.hex()}"


@dataclass
class Destination:
    name: str
    country: str
    base_cost: float
    active: bool = True
    id: Optional[int] = None


@dataclass
class PackageStop:
    package_id: int
    destination_id: int
    visit_order: int
    destination_name: str = ""
    id: Optional[int] = None


@dataclass
class TravelPackage:
    name: str
    active: bool = True
    id: Optional[int] = None
    stops: list[PackageStop] = field(default_factory=list)
    description: str = ""


@dataclass
class PackageDeparture:
    package_id: int
    start_date: str
    end_date: str
    price: float
    capacity: int
    id: Optional[int] = None


@dataclass
class Passenger:
    reservation_id: int
    full_name: str
    document_id: str
    id: Optional[int] = None


@dataclass
class Reservation:
    user_id: int
    departure_id: int
    total_price: float
    status: str = "CONFIRMED"
    created_at: str = ""
    id: Optional[int] = None
    passengers: list[Passenger] = field(default_factory=list)


@dataclass
class StageProgress:
    passenger_id: int
    stop_id: int
    status: str = "PENDING"
    updated_by: Optional[int] = None
    updated_at: str = ""
    id: Optional[int] = None


# Alias de compatibilidad entre capas
TourPackage = TravelPackage
Package = TravelPackage
ItineraryStop = PackageStop
PackageItineraryStop = PackageStop
Departure = PackageDeparture
PassengerStageProgress = StageProgress