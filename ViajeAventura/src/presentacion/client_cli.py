
from src.negocio.models import UserAccount
from src.negocio.package_service import PackageService
from src.negocio.reservation_service import ReservationService
from src.seguridad.input_sanitizer import InputSanitizer


class ClientCLI:
    def __init__(
        self,
        package_service: PackageService,
        reservation_service: ReservationService,
        current_user: UserAccount,
    ) -> None:
        self.package_service = package_service
        self.reservation_service = reservation_service
        self.current_user = current_user

    def run(self) -> None:
        while True:
            print(
                f"\n=== PORTAL CLIENTE VIAJES AVENTURA "
                f"({self.current_user.email}) ==="
            )
            print("1. Consultar paquetes y salidas disponibles")
            print("2. Reservar paquete turístico")
            print("3. Ver mis reservas y progreso de viaje")
            print("0. Cerrar sesión")

            try:
                option = InputSanitizer.sanitize_menu_option(
                    input("Seleccione una opción: "),
                    ("0", "1", "2", "3"),
                )

                if option == "1":
                    self._browse_packages()

                elif option == "2":
                    self._make_reservation()

                elif option == "3":
                    self._view_my_reservations()

                else:
                    print("Sesión cerrada.")
                    return

            except ValueError as err:
                print(f"[Error de validación] {err}")

            except Exception as err:
                print(f"[Error inesperado] {err}")

    def _browse_packages(self) -> None:
        print("\n--- Paquetes Turísticos Disponibles ---")

        # Obtener todos los paquetes y filtrar los activos.
        packages = self.package_service.list_packages()
        packages = [
            pkg for pkg in packages
            if pkg.active
        ]

        if not packages:
            print(
                "No hay paquetes turísticos disponibles "
                "en este momento."
            )
            return

        # Obtener todas las salidas una sola vez.
        all_departures = self.package_service.list_departures()

        for pkg in packages:
            print(f"\nPaquete [{pkg.id}]: {pkg.name}")

            # Mostrar solamente las salidas de este paquete.
            departures = [
                dep for dep in all_departures
                if dep.package_id == pkg.id
            ]

            if not departures:
                print("  Sin salidas programadas.")
                continue

            for dep in departures:
                f_inicio = InputSanitizer.format_date_cl(
                    dep.start_date
                )

                f_fin = InputSanitizer.format_date_cl(
                    dep.end_date
                )

                precio = InputSanitizer.format_clp(
                    dep.price
                )

                print(
                    f"  -> Salida #{dep.id} | "
                    f"{f_inicio} al {f_fin} | "
                    f"Valor: {precio} por persona | "
                    f"Cupos disponibles: {dep.capacity}"
                )

    def _make_reservation(self) -> None:
        self._browse_packages()

        print("\n--- Nueva Reserva ---")

        departure_id = InputSanitizer.sanitize_positive_int(
            input("ID de la salida que desea reservar: "),
            "ID de salida",
        )

        passenger_count = InputSanitizer.sanitize_positive_int(
            input("Cantidad de pasajeros (1 a 20): "),
            "cantidad de pasajeros",
            max_value=20,
        )

        passengers_data: list[dict[str, str]] = []
        seen_ruts: set[str] = set()

        for idx in range(1, passenger_count + 1):
            print(f"\nDatos del Pasajero #{idx}:")

            full_name = InputSanitizer.sanitize_person_name(
                input(
                    "  Nombre y apellido "
                    "(ej: Camila Rojas): "
                ),
                f"nombre pasajero #{idx}",
            )

            rut = InputSanitizer.sanitize_rut(
                input("  RUT chileno (ej: 12.345.678-5): ")
            )

            if rut in seen_ruts:
                raise ValueError(
                    f"El RUT {rut} está duplicado "
                    "en la misma reserva."
                )

            seen_ruts.add(rut)

            passengers_data.append(
                {
                    "full_name": full_name,
                    "document_id": rut,
                }
            )

        reservation = self.reservation_service.create_reservation(
            user_id=self.current_user.id,
            departure_id=departure_id,
            passengers_data=passengers_data,
        )

        print(
            f"\nReserva #{reservation.id} confirmada exitosamente. "
            f"Total a pagar: "
            f"{InputSanitizer.format_clp(reservation.total_price)}."
        )

    def _view_my_reservations(self) -> None:
        print("\n--- Mis Reservas y Progreso de Itinerario ---")

        reservations = (
            self.reservation_service.list_user_reservations(
                self.current_user.id
            )
        )

        if not reservations:
            print("Aún no tienes reservas registradas.")
            return

        status_labels = {
            "PENDING": "Pendiente",
            "IN_PROGRESS": "En curso",
            "COMPLETED": "Completado",
        }

        for res in reservations:
            print(
                f"\nReserva #{res.id} | "
                f"Estado: {res.status} | "
                f"Total: "
                f"{InputSanitizer.format_clp(res.total_price)}"
            )

            details = (
                self.reservation_service.get_reservation_progress(
                    self.current_user.id,
                    res.id,
                )
            )

            if not details:
                print("  No hay información de progreso disponible.")
                continue

            for item in details:
                estado_es = status_labels.get(
                    item["status"],
                    item["status"],
                )

                print(
                    f"  - Pasajero: {item['passenger_name']} "
                    f"({item['document_id']}) | "
                    f"Parada {item['visit_order']}: "
                    f"{item['destination_name']} "
                    f"-> [{estado_es}]"
                )
