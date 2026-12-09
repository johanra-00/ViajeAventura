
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

    def _update_passenger_stage(self) -> None:
        print("\n--- Actualizar Progreso de Etapa por Pasajero ---")

        passenger_id = InputSanitizer.sanitize_positive_int(
            input("ID del pasajero: "),
            "ID de pasajero"
        )

        stop_id = InputSanitizer.sanitize_positive_int(
            input("ID de la parada del itinerario: "),
            "ID de parada"
        )

        print(
            "Estados disponibles: "
            "1. Pendiente | 2. En curso | 3. Completado"
        )

        status = InputSanitizer.sanitize_stage_status(
            input("Seleccione nuevo estado: ")
        )

        self.reservation_service.update_passenger_stage(
            passenger_id=passenger_id,
            stop_id=stop_id,
            status=status,
            admin=self.current_user,
        )

        print(
            f"Progreso actualizado a '{status}' "
            f"para pasajero #{passenger_id} "
            f"en parada #{stop_id}."
        )
