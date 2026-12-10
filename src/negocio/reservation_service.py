
from typing import List

from src.negocio.models import Reservation, UserAccount
from src.persistencia.package_dao import PackageDAO
from src.persistencia.reservation_dao import ReservationDAO


class ReservationService:
    def __init__(
        self,
        reservation_dao: ReservationDAO,
        package_dao: PackageDAO,
    ) -> None:
        self.reservation_dao = reservation_dao
        self.package_dao = package_dao

    def create_reservation(
        self,
        user_id: int,
        departure_id: int,
        passengers_data: List[dict[str, str]],
    ) -> Reservation:

        if not passengers_data:
            raise ValueError(
                "Debe ingresar al menos un pasajero para la reserva."
            )

        departure = next(
            (
                dep
                for dep in self.package_dao.list_departures()
                if dep.id == departure_id
            ),
            None,
        )

        if not departure:
            raise ValueError(
                f"No existe la salida con ID {departure_id}."
            )

        if len(passengers_data) > departure.available_seats():
            raise ValueError(
                f"Cupos insuficientes. Solicitados: "
                f"{len(passengers_data)}, disponibles: "
                f"{departure.available_seats()}."
            )

        package = self.package_dao.get_package_by_id(
            departure.package_id
        )

        if not package:
            raise ValueError(
                "No se encontró el paquete asociado a la salida."
            )

        if not package.active:
            raise ValueError(
                "El paquete turístico no está disponible."
            )

        for passenger in passengers_data:
            if not passenger.get("full_name"):
                raise ValueError(
                    "El nombre del pasajero es obligatorio."
                )

            if not passenger.get("document_id"):
                raise ValueError(
                    "El RUT del pasajero es obligatorio."
                )

        return self.reservation_dao.create_reservation_with_passengers(
            user_id=user_id,
            departure_id=departure_id,
            passengers_data=passengers_data,
        )

    def list_user_reservations(
        self,
        user_id: int,
    ) -> List[Reservation]:
        return self.reservation_dao.list_by_user(user_id)

    def get_user_history(
        self,
        user_id: int,
    ) -> List[Reservation]:
        return self.list_user_reservations(user_id)

    def get_reservation_progress(
        self,
        user_id: int,
        reservation_id: int,
    ) -> list[dict]:
        return self.reservation_dao.get_reservation_progress(
            user_id=user_id,
            reservation_id=reservation_id,
        )

    def list_all_passenger_stages(self) -> list[dict]:
        return self.reservation_dao.list_all_passenger_stages()

    def update_passenger_stage(
        self,
        passenger_id: int,
        stop_id: int,
        status: str,
        admin: UserAccount,
    ) -> None:

        if admin.role != "ADMIN":
            raise ValueError(
                "Acceso denegado: se requiere rol de administrador."
            )

        if status not in (
            "PENDING",
            "IN_PROGRESS",
            "COMPLETED",
        ):
            raise ValueError(
                "Estado inválido. Use PENDING, IN_PROGRESS o COMPLETED."
            )

        updated = self.reservation_dao.update_stage_status(
            passenger_id=passenger_id,
            stop_id=stop_id,
            status=status,
            admin_id=admin.id,
        )

        if not updated:
            raise ValueError(
                f"No se encontró una relación válida entre "
                f"el pasajero #{passenger_id} y la parada #{stop_id}."
            )
