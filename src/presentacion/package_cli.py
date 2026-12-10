
from typing import List, Tuple

from src.negocio.destination_service import DestinationService
from src.negocio.package_service import PackageService


class PackageCLI:
    def __init__(
        self,
        package_service: PackageService,
        destination_service: DestinationService,
    ) -> None:
        self.package_service = package_service
        self.destination_service = destination_service

    def run(self) -> None:
        while True:
            print("\n=== VIAJES AVENTURA - PAQUETES TURÍSTICOS Y SALIDAS ===")
            print("1. Crear paquete turístico (combinar destinos)")
            print("2. Listar paquetes turísticos e itinerarios")
            print("3. Programar fecha de salida (fechas, precio y cupos)")
            print("4. Consultar salidas y disponibilidad de cupos")
            print("0. Volver al panel administrador")

            option = input("Seleccione una opción: ").strip()

            try:
                if option == "1":
                    self._handle_create_package()
                elif option == "2":
                    self._handle_list_packages()
                elif option == "3":
                    self._handle_schedule_departure()
                elif option == "4":
                    self._handle_list_departures()
                elif option == "0":
                    break
                else:
                    print("Opción inválida. Intente nuevamente.")

            except ValueError as err:
                print(f"[Error de validación] {err}")

            except Exception as err:
                print(f"[Error inesperado] {err}")

    def _handle_create_package(self) -> None:
        destinations = self.destination_service.get_destinations(
            include_retired=False
        )

        if len(destinations) < 2:
            print(
                "Debe registrar al menos 2 destinos activos "
                "antes de crear un paquete."
            )
            return

        print("\nDestinos disponibles:")
        print("ID  | Destino            | País            | Costo Base")
        print("-" * 58)

        for destination in destinations:
            print(
                f"{destination.id:<3} | "
                f"{destination.name:<18} | "
                f"{destination.country:<15} | "
                f"${destination.base_cost:,.2f}"
            )

        name = input(
            "\nNombre del nuevo paquete turístico: "
        ).strip()

        if not name:
            raise ValueError(
                "El nombre del paquete es obligatorio."
            )

        count = self._read_int(
            "¿Cuántos destinos tendrá el itinerario? (mínimo 2): "
        )

        if count < 2:
            raise ValueError(
                "El itinerario debe tener al menos 2 destinos."
            )

        if count > len(destinations):
            raise ValueError(
                "No puede seleccionar más destinos de los disponibles."
            )

        available_ids = {
            destination.id for destination in destinations
        }

        stops_input: List[Tuple[int, int]] = []
        selected_ids = set()

        for order in range(1, count + 1):
            dest_id = self._read_int(
                f"ID del destino para la etapa #{order}: "
            )

            if dest_id not in available_ids:
                raise ValueError(
                    f"El destino con ID {dest_id} no está disponible."
                )

            if dest_id in selected_ids:
                raise ValueError(
                    "No puede seleccionar el mismo destino más de una vez."
                )

            selected_ids.add(dest_id)
            stops_input.append((dest_id, order))

        created = self.package_service.create_package(
            name,
            stops_input,
        )

        print(
            f"\nPaquete '{created.name}' creado con ID {created.id}."
        )

        print(
            f"Costo base calculado: "
            f"${created.calculate_base_cost():,.2f}"
        )

    def _handle_list_packages(self) -> None:
        packages = self.package_service.list_packages()

        if not packages:
            print("\nNo hay paquetes turísticos registrados.")
            return

        print(
            "\nID  | Paquete Turístico        | "
            "Itinerario (Orden de visita)           | Costo Base"
        )
        print("-" * 88)

        for package in packages:
            route = " -> ".join(
                f"{stop.visit_order}.{stop.destination.name}"
                for stop in package.stops
            )

            print(
                f"{package.id:<3} | "
                f"{package.name:<24} | "
                f"{route:<40} | "
                f"${package.calculate_base_cost():,.2f}"
            )

    def _handle_schedule_departure(self) -> None:
        self._handle_list_packages()

        packages = self.package_service.list_packages()

        if not packages:
            print(
                "\nPrimero debe crear un paquete turístico."
            )
            return

        package_id = self._read_int(
            "\nID del paquete turístico a programar: "
        )

        start_date = input(
            "Fecha de inicio (AAAA-MM-DD): "
        ).strip()

        end_date = input(
            "Fecha de término (AAAA-MM-DD): "
        ).strip()

        price = self._read_float(
            "Precio por pasajero: "
        )

        capacity = self._read_int(
            "Cantidad de cupos disponibles: "
        )

        departure = self.package_service.schedule_departure(
            package_id=package_id,
            start_date_str=start_date,
            end_date_str=end_date,
            price=price,
            capacity=capacity,
        )

        print(
            f"\nSalida ID {departure.id} programada para "
            f"'{departure.package_name}' "
            f"({departure.start_date} al {departure.end_date})."
        )

    def _handle_list_departures(self) -> None:
        departures = self.package_service.list_departures()

        if not departures:
            print("\nNo hay fechas de salida programadas.")
            return

        print(
            "\nID  | Paquete Turístico        | Inicio     | "
            "Fin        | Precio     | Cupos | Estado"
        )
        print("-" * 92)

        for departure in departures:
            available = departure.available_seats()

            status = (
                f"{available}/{departure.capacity} disp."
                if available > 0
                else "Agotado"
            )

            print(
                f"{departure.id:<3} | "
                f"{departure.package_name:<24} | "
                f"{departure.start_date} | "
                f"{departure.end_date} | "
                f"${departure.price:<9,.2f} | "
                f"{departure.capacity:<5} | "
                f"{status}"
            )

    @staticmethod
    def _read_int(prompt: str) -> int:
        try:
            return int(input(prompt).strip())

        except ValueError as exc:
            raise ValueError(
                "Debe ingresar un número entero válido."
            ) from exc

    @staticmethod
    def _read_float(prompt: str) -> float:
        try:
            return float(input(prompt).strip())

        except ValueError as exc:
            raise ValueError(
                "Debe ingresar un monto numérico válido."
            ) from exc
