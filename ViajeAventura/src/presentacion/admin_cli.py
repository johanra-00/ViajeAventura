
from src.negocio.models import UserAccount
from src.seguridad.input_sanitizer import InputSanitizer


class AdminCLI:
    def __init__(
        self,
        current_user: UserAccount,
        destination_cli,
        package_cli,
        reservation_service,
    ) -> None:
        self.current_user = current_user
        self.destination_cli = destination_cli
        self.package_cli = package_cli
        self.reservation_service = reservation_service

    def run(self) -> None:
        while True:
            display_name = self.current_user.full_name or self.current_user.email

            print(f"\n=== PANEL ADMINISTRACIÓN ({display_name}) ===")
            print("1. Gestionar destinos turísticos")
            print("2. Gestionar paquetes y salidas (CLP / DD-MM-AAAA)")
            print("3. Actualizar progreso de etapa por pasajero")
            print("0. Cerrar sesión")

            try:
                option = InputSanitizer.sanitize_menu_option(
                    input("Seleccione una opción: "),
                    ("0", "1", "2", "3")
                )

                if option == "1":
                    self.destination_cli.run()

                elif option == "2":
                    self.package_cli.run()

                elif option == "3":
                    self._update_passenger_stage()

                else:
                    print("Sesión cerrada.")
                    return

            except ValueError as err:
                print(f"[Error de validación] {err}")

            except Exception as err:
                print(f"[Error inesperado] {err}")

    @staticmethod
    def _status_label(status: str) -> str:
        labels = {
            "PENDING": "Pendiente",
            "IN_PROGRESS": "En curso",
            "COMPLETED": "Completado",
        }
        return labels.get(str(status).upper(), str(status))

    def _update_passenger_stage(self) -> None:
        print("\n" + "=" * 100)
        print("              GESTIÓN DEL PROGRESO DE VIAJE")
        print("=" * 100)

        stages = self.reservation_service.list_all_passenger_stages()

        if not stages:
            print("No existen pasajeros ni etapas disponibles para actualizar.")
            return

        print("\nPASAJEROS Y ETAPAS DISPONIBLES")
        print("-" * 112)
        print(
            f"{'ID PAS.':<8} {'PASAJERO':<24} {'RES.':<6} "
            f"{'PAQUETE':<18} {'ID ETAPA':<9} {'DESTINO':<20} {'ESTADO ACTUAL':<14}"
        )
        print("-" * 112)

        for item in stages:
            print(
                f"{item['passenger_id']:<8} "
                f"{str(item['passenger_name'])[:23]:<24} "
                f"{item['reservation_id']:<6} "
                f"{str(item['package_name'])[:17]:<18} "
                f"{item['stop_id']:<9} "
                f"{str(item['destination_name'])[:19]:<20} "
                f"{self._status_label(item['status']):<14}"
            )

        print("-" * 112)
        print("\nIngrese el ID del pasajero que desea modificar.")

        passenger_id = InputSanitizer.sanitize_positive_int(
            input("ID del pasajero: "),
            "ID de pasajero"
        )

        available_stages = [
            item for item in stages
            if int(item["passenger_id"]) == passenger_id
        ]

        if not available_stages:
            raise ValueError(
                f"No existe el pasajero #{passenger_id} en los registros disponibles."
            )

        print(f"\nETAPAS DEL PASAJERO #{passenger_id}")
        print("-" * 65)

        for item in available_stages:
            print(
                f"ID etapa: {item['stop_id']} | "
                f"Destino: {item['destination_name']} | "
                f"Estado actual: {self._status_label(item['status'])}"
            )

        print("-" * 65)

        stop_id = InputSanitizer.sanitize_positive_int(
            input("ID de la etapa que desea modificar: "),
            "ID de etapa"
        )

        selected_stage = next(
            (
                item for item in available_stages
                if int(item["stop_id"]) == stop_id
            ),
            None,
        )

        if not selected_stage:
            raise ValueError(
                f"La etapa #{stop_id} no corresponde al pasajero #{passenger_id}."
            )

        print("\nSELECCIONE EL NUEVO ESTADO")
        print("1. Pendiente")
        print("2. En curso")
        print("3. Completado")

        status = InputSanitizer.sanitize_stage_status(
            input("Nuevo estado: ")
        )

        previous_status = self._status_label(selected_stage["status"])
        new_status = self._status_label(status)

        self.reservation_service.update_passenger_stage(
            passenger_id=passenger_id,
            stop_id=stop_id,
            status=status,
            admin=self.current_user,
        )

        print("\n" + "=" * 58)
        print("       ACTUALIZACIÓN DE PROGRESO REGISTRADA")
        print("=" * 58)
        print(f"Pasajero       : {selected_stage['passenger_name']}")
        print(f"ID de pasajero : #{passenger_id}")
        print(f"Reserva        : #{selected_stage['reservation_id']}")
        print(f"Destino        : {selected_stage['destination_name']}")
        print(f"ID de etapa    : #{stop_id}")
        print(f"Estado anterior: {previous_status}")
        print(f"Estado nuevo   : {new_status}")
        print("=" * 58)
        print("El progreso del pasajero se ha actualizado correctamente.")
