from src.negocio.models import Passenger, Reservation
from src.persistencia.conexion import DatabaseConnection


class ReservationDAO:
    def __init__(self, db: DatabaseConnection) -> None:
        self.db = db

    def _placeholder(self) -> str:
        return (
            "%s"
            if getattr(self.db, "engine", "sqlite") == "mysql"
            else "?"
        )

    def _get_existing_tables(self, cursor) -> set[str]:
        engine = getattr(self.db, "engine", "sqlite")

        if engine == "mysql":
            cursor.execute("SHOW TABLES")
        else:
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )

        return {
            str(row[0]).lower()
            for row in cursor.fetchall()
        }

    def _resolve_schema_names(self, cursor) -> dict[str, str]:
        tables = self._get_existing_tables(cursor)

        def pick(
            candidates: tuple[str, ...],
            fallback: str,
        ) -> str:
            for name in candidates:
                if name.lower() in tables:
                    return name
            return fallback

        return {
            "packages": pick(
                ("travel_packages", "packages"),
                "travel_packages",
            ),
            "departures": pick(
                ("package_departures", "departures"),
                "package_departures",
            ),
            "stops": pick(
                (
                    "package_stops",
                    "package_itinerary",
                    "itinerary_stops",
                ),
                "itinerary_stops",
            ),
            "progress": pick(
                (
                    "passenger_stage_progress",
                    "stage_progress",
                ),
                "stage_progress",
            ),
        }

    def create_reservation_with_passengers(
        self,
        user_id: int,
        departure_id: int,
        passengers_data: list[dict[str, str]],
    ) -> Reservation:

        p = self._placeholder()
        conn = self.db.get_connection()

        try:
            cursor = conn.cursor()
            schema = self._resolve_schema_names(cursor)

            dep_tbl = schema["departures"]
            stops_tbl = schema["stops"]
            prog_tbl = schema["progress"]

            cursor.execute(
                f"""
                SELECT package_id, price, capacity
                FROM {dep_tbl}
                WHERE id = {p}
                """,
                (departure_id,),
            )

            dep_row = cursor.fetchone()

            if not dep_row:
                raise ValueError(
                    f"La salida #{departure_id} no existe."
                )

            package_id = int(dep_row[0])
            unit_price = float(dep_row[1])
            available_capacity = int(dep_row[2])

            requested_seats = len(passengers_data)

            if requested_seats <= 0:
                raise ValueError(
                    "Debe registrar al menos un pasajero."
                )

            if available_capacity < requested_seats:
                raise ValueError(
                    f"Cupos insuficientes para la salida "
                    f"#{departure_id}. Disponibles: "
                    f"{available_capacity}, solicitados: "
                    f"{requested_seats}."
                )

            total_price = unit_price * requested_seats

            cursor.execute(
                f"""
                INSERT INTO reservations
                    (
                        user_id,
                        departure_id,
                        created_at,
                        unit_price,
                        total_price,
                        status
                    )
                VALUES (
                    {p},
                    {p},
                    CURRENT_TIMESTAMP,
                    {p},
                    {p},
                    {p}
                )
                """,
                (
                    user_id,
                    departure_id,
                    unit_price,
                    total_price,
                    "CONFIRMED",
                ),
            )

            reservation_id = cursor.lastrowid

            cursor.execute(
                f"""
                UPDATE {dep_tbl}
                SET capacity = capacity - {p}
                WHERE id = {p}
                """,
                (requested_seats, departure_id),
            )

            cursor.execute(
                f"""
                SELECT id
                FROM {stops_tbl}
                WHERE package_id = {p}
                ORDER BY visit_order ASC
                """,
                (package_id,),
            )

            stop_ids = [
                int(row[0])
                for row in cursor.fetchall()
            ]

            created_passengers: list[Passenger] = []

            for item in passengers_data:
                cursor.execute(
                    f"""
                    INSERT INTO passengers
                        (reservation_id, full_name, document_id)
                    VALUES ({p}, {p}, {p})
                    """,
                    (
                        reservation_id,
                        item["full_name"],
                        item["document_id"],
                    ),
                )

                passenger_id = cursor.lastrowid

                created_passengers.append(
                    Passenger(
                        id=passenger_id,
                        reservation_id=reservation_id,
                        full_name=item["full_name"],
                        document_id=item["document_id"],
                    )
                )

                for stop_id in stop_ids:
                    cursor.execute(
                        f"""
                        INSERT INTO {prog_tbl}
                            (
                                passenger_id,
                                stop_id,
                                status,
                                updated_at,
                                updated_by
                            )
                        VALUES (
                            {p},
                            {p},
                            {p},
                            CURRENT_TIMESTAMP,
                            {p}
                        )
                        """,
                        (
                            passenger_id,
                            stop_id,
                            "PENDING",
                            user_id,
                        ),
                    )

            conn.commit()

            return Reservation(
                id=reservation_id,
                user_id=user_id,
                departure_id=departure_id,
                total_price=total_price,
                status="CONFIRMED",
                passengers=created_passengers,
            )

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    def list_by_user(
        self,
        user_id: int,
    ) -> list[Reservation]:

        p = self._placeholder()
        conn = self.db.get_connection()

        try:
            cursor = conn.cursor()

            cursor.execute(
                f"""
                SELECT
                    id,
                    user_id,
                    departure_id,
                    total_price,
                    status
                FROM reservations
                WHERE user_id = {p}
                ORDER BY id DESC
                """,
                (user_id,),
            )

            return [
                Reservation(
                    id=row[0],
                    user_id=row[1],
                    departure_id=row[2],
                    total_price=float(row[3]),
                    status=row[4],
                )
                for row in cursor.fetchall()
            ]

        finally:
            conn.close()

    def get_reservation_progress(
        self,
        user_id: int,
        reservation_id: int,
    ) -> list[dict]:

        p = self._placeholder()
        conn = self.db.get_connection()

        try:
            cursor = conn.cursor()
            schema = self._resolve_schema_names(cursor)

            dep_tbl = schema["departures"]
            stops_tbl = schema["stops"]
            prog_tbl = schema["progress"]

            query = f"""
                SELECT
                    pa.full_name,
                    pa.document_id,
                    st.visit_order,
                    d.name,
                    COALESCE(pr.status, 'PENDING') AS status
                FROM passengers pa
                INNER JOIN reservations r
                    ON pa.reservation_id = r.id
                INNER JOIN {dep_tbl} dep
                    ON r.departure_id = dep.id
                INNER JOIN {stops_tbl} st
                    ON st.package_id = dep.package_id
                INNER JOIN destinations d
                    ON st.destination_id = d.id
                LEFT JOIN {prog_tbl} pr
                    ON pr.passenger_id = pa.id
                    AND pr.stop_id = st.id
                WHERE r.user_id = {p}
                    AND r.id = {p}
                ORDER BY
                    pa.id ASC,
                    st.visit_order ASC
            """

            cursor.execute(
                query,
                (user_id, reservation_id),
            )

            return [
                {
                    "passenger_name": row[0],
                    "document_id": row[1],
                    "visit_order": row[2],
                    "destination_name": row[3],
                    "status": row[4],
                }
                for row in cursor.fetchall()
            ]

        finally:
            conn.close()

    def list_all_passenger_stages(self) -> list[dict]:
        conn = self.db.get_connection()

        try:
            cursor = conn.cursor()
            schema = self._resolve_schema_names(cursor)

            pkg_tbl = schema["packages"]
            dep_tbl = schema["departures"]
            stops_tbl = schema["stops"]
            prog_tbl = schema["progress"]

            query = f"""
                SELECT
                    pa.id AS passenger_id,
                    pa.full_name AS passenger_name,
                    pa.document_id AS document_id,
                    r.id AS reservation_id,
                    pk.name AS package_name,
                    dep.start_date AS start_date,
                    st.id AS stop_id,
                    st.visit_order AS visit_order,
                    d.name AS destination_name,
                    COALESCE(pr.status, 'PENDING') AS status
                FROM passengers pa
                INNER JOIN reservations r
                    ON pa.reservation_id = r.id
                INNER JOIN {dep_tbl} dep
                    ON r.departure_id = dep.id
                INNER JOIN {pkg_tbl} pk
                    ON dep.package_id = pk.id
                INNER JOIN {stops_tbl} st
                    ON st.package_id = pk.id
                INNER JOIN destinations d
                    ON st.destination_id = d.id
                LEFT JOIN {prog_tbl} pr
                    ON pr.passenger_id = pa.id
                    AND pr.stop_id = st.id
                ORDER BY
                    r.id DESC,
                    pa.id ASC,
                    st.visit_order ASC
            """

            cursor.execute(query)

            return [
                {
                    "passenger_id": row[0],
                    "passenger_name": row[1],
                    "document_id": row[2],
                    "reservation_id": row[3],
                    "package_name": row[4],
                    "start_date": row[5],
                    "stop_id": row[6],
                    "visit_order": row[7],
                    "destination_name": row[8],
                    "status": row[9],
                }
                for row in cursor.fetchall()
            ]

        finally:
            conn.close()

    def update_stage_status(
        self,
        passenger_id: int,
        stop_id: int,
        status: str,
        admin_id: int,
    ) -> bool:

        p = self._placeholder()
        conn = self.db.get_connection()

        try:
            cursor = conn.cursor()
            schema = self._resolve_schema_names(cursor)

            dep_tbl = schema["departures"]
            stops_tbl = schema["stops"]
            prog_tbl = schema["progress"]

            # Verificar que el pasajero y la parada
            # pertenezcan al mismo viaje.
            cursor.execute(
                f"""
                SELECT pa.id
                FROM passengers pa
                INNER JOIN reservations r
                    ON pa.reservation_id = r.id
                INNER JOIN {dep_tbl} dep
                    ON r.departure_id = dep.id
                INNER JOIN {stops_tbl} st
                    ON st.package_id = dep.package_id
                WHERE pa.id = {p}
                    AND st.id = {p}
                """,
                (passenger_id, stop_id),
            )

            if not cursor.fetchone():
                return False

            # Consultar el estado actual antes de modificarlo.
            cursor.execute(
                f"""
                SELECT status
                FROM {prog_tbl}
                WHERE passenger_id = {p}
                    AND stop_id = {p}
                """,
                (passenger_id, stop_id),
            )

            progress_row = cursor.fetchone()

            if progress_row:
                previous_status = progress_row[0]
            else:
                previous_status = "PENDING"

            # Registrar el cambio en el historial.
            cursor.execute(
                f"""
                INSERT INTO stage_progress_history
                    (
                        passenger_id,
                        stop_id,
                        previous_status,
                        new_status,
                        changed_at,
                        changed_by
                    )
                VALUES (
                    {p},
                    {p},
                    {p},
                    {p},
                    CURRENT_TIMESTAMP,
                    {p}
                )
                """,
                (
                    passenger_id,
                    stop_id,
                    previous_status,
                    status,
                    admin_id,
                ),
            )

            # Actualizar el estado vigente.
            if progress_row:
                cursor.execute(
                    f"""
                    UPDATE {prog_tbl}
                    SET
                        status = {p},
                        updated_at = CURRENT_TIMESTAMP,
                        updated_by = {p}
                    WHERE passenger_id = {p}
                        AND stop_id = {p}
                    """,
                    (
                        status,
                        admin_id,
                        passenger_id,
                        stop_id,
                    ),
                )

            else:
                cursor.execute(
                    f"""
                    INSERT INTO {prog_tbl}
                        (
                            passenger_id,
                            stop_id,
                            status,
                            updated_at,
                            updated_by
                        )
                    VALUES (
                        {p},
                        {p},
                        {p},
                        CURRENT_TIMESTAMP,
                        {p}
                    )
                    """,
                    (
                        passenger_id,
                        stop_id,
                        status,
                        admin_id,
                    ),
                )

            conn.commit()
            return True

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    def get_stage_history(
        self,
        passenger_id: int,
        stop_id: int,
    ) -> list[dict]:

        p = self._placeholder()
        conn = self.db.get_connection()

        try:
            cursor = conn.cursor()

            cursor.execute(
                f"""
                SELECT
                    id,
                    passenger_id,
                    stop_id,
                    previous_status,
                    new_status,
                    changed_at,
                    changed_by
                FROM stage_progress_history
                WHERE passenger_id = {p}
                    AND stop_id = {p}
                ORDER BY id ASC
                """,
                (passenger_id, stop_id),
            )

            return [
                {
                    "id": row[0],
                    "passenger_id": row[1],
                    "stop_id": row[2],
                    "previous_status": row[3],
                    "new_status": row[4],
                    "changed_at": row[5],
                    "changed_by": row[6],
                }
                for row in cursor.fetchall()
            ]

        finally:
            conn.close()
