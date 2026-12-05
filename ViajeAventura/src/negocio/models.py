
from dataclasses import dataclass, field
from datetime import date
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

        clean_rut = (
            InputSanitizer.sanitize_rut(rut)
            if rut.strip()
            else ""
        )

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

        if (
            not self.password_hash
            or not self.password_hash.startswith("pbkdf2_sha256$")
        ):
            raise ValueError("Formato de hash de contraseña inválido.")

    def authenticate(self, plain_password: str) -> bool:
        if (
            not plain_password
            or not self.password_hash.startswith("pbkdf2_sha256$")
        ):
            return False

        try:
            _, iter_str, salt_hex, expected_hash_hex = (
                self.password_hash.split("$", 3)
            )

            iterations = int(iter_str)
            salt = bytes.fromhex(salt_hex)

            candidate_hash = hashlib.pbkdf2_hmac(
                "sha256",
                plain_password.encode("utf-8"),
                salt,
                iterations,
            ).hex()

            return hmac.compare_digest(
                candidate_hash,
                expected_hash_hex,
            )

        except (ValueError, TypeError):
            return False

    @staticmethod
    def _validate_password_strength(plain_password: str) -> None:
        InputSanitizer.sanitize_password_input(plain_password)

        if len(plain_password) < 8 or len(plain_password) > 128:
            raise ValueError(
                "La contraseña debe tener entre 8 y 128 caracteres."
            )

        if not re.search(r"[A-Z]", plain_password):
            raise ValueError(
                "La contraseña debe incluir al menos una letra mayúscula."
            )

        if not re.search(r"[a-z]", plain_password):
            raise ValueError(
                "La contraseña debe incluir al menos una letra minúscula."
            )

        if not re.search(r"\d", plain_password):
            raise ValueError(
                "La contraseña debe incluir al menos un número."
            )

    @classmethod
    def _hash_password(cls, plain_password: str) -> str:
        salt = secrets.token_bytes(16)

        dk = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt,
            cls._ITERATIONS,
        )

        return (
            f"pbkdf2_sha256${cls._ITERATIONS}"
            f"${salt.hex()}${dk.hex()}"
        )


@dataclass
class Destination:
    name: str
    country: str
    base_cost: float
    active: bool = True
    id: Optional[int] = None

    def validate(self) -> None:
        self.name = self.name.strip()
        self.country = self.country.strip()

        if not self.name or not self.name.replace(" ", "").isalpha():
            raise ValueError("Ingrese un nombre de país válido.")

        if not self.country or not self.country.replace(" ", "").isalpha():
            raise ValueError("Ingrese un país válido.")

        if self.name.lower() != self.country.lower():
            raise ValueError(
                "El destino debe corresponder al país ingresado."
            )

        if self.base_cost <= 0:
            raise ValueError(
                "El costo base debe ser mayor que cero."
            )


@dataclass
class PackageStop:
    destination: Destination
    visit_order: int
    id: Optional[int] = None
    package_id: Optional[int] = None

    @property
    def destination_id(self) -> Optional[int]:
        return self.destination.id

    @property
    def destination_name(self) -> str:
        return self.destination.name


@dataclass
class TravelPackage:
    name: str
    active: bool = True
    id: Optional[int] = None
    stops: list[PackageStop] = field(default_factory=list)
    description: str = ""

    def add_stop(
        self,
        destination: Destination,
        visit_order: int,
    ) -> None:
        if not destination.active:
            raise ValueError(
                "No se puede agregar un destino retirado."
            )

        if any(
            stop.destination.id == destination.id
            for stop in self.stops
        ):
            raise ValueError(
                "No se puede repetir un destino."
            )

        self.stops.append(
            PackageStop(
                destination=destination,
                visit_order=visit_order,
            )
        )

    def validate_itinerary(self) -> None:
        self.name = self.name.strip()

        if not self.name:
            raise ValueError(
                "El nombre del paquete es obligatorio."
            )

        if len(self.stops) < 2:
            raise ValueError(
                "El itinerario debe tener al menos 2 destinos."
            )

        orders = [
            stop.visit_order for stop in self.stops
        ]

        if len(orders) != len(set(orders)):
            raise ValueError(
                "No se puede repetir el orden de las etapas."
            )

        if sorted(orders) != list(range(1, len(orders) + 1)):
            raise ValueError(
                "El orden de las etapas debe ser consecutivo."
            )

    def calculate_base_cost(self) -> float:
        return sum(
            stop.destination.base_cost
            for stop in self.stops
        )


@dataclass
class PackageDeparture:
    package_id: int
    start_date: date
    end_date: date
    price: float
    capacity: int
    id: Optional[int] = None
    package_name: str = ""
    booked_seats: int = 0

    def validate(self) -> None:
        if self.end_date <= self.start_date:
            raise ValueError(
                "La fecha de término debe ser posterior a la fecha de inicio."
            )

        if self.price <= 0:
            raise ValueError(
                "El precio debe ser mayor que cero."
            )

        if self.capacity <= 0:
            raise ValueError(
                "La cantidad de cupos debe ser mayor que cero."
            )

    def available_seats(self) -> int:
        return max(
            0,
            self.capacity - self.booked_seats
        )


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
