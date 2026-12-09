
from typing import Optional
from src.negocio.models import UserAccount


class UserDAO:
    def __init__(self, db) -> None:
        self.db = db
        self._ensure_chilean_columns()

    def _placeholder(self) -> str:
        return "%s" if getattr(self.db, "engine", "sqlite") == "mysql" else "?"

    def _ensure_chilean_columns(self) -> None:
        if getattr(self.db, "engine", "sqlite") != "sqlite":
            return

        conn = self.db.get_connection()

        try:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(users)")
            existing_cols = {row[1] for row in cursor.fetchall()}

            if existing_cols:
                if "full_name" not in existing_cols:
                    cursor.execute(
                        "ALTER TABLE users ADD COLUMN full_name TEXT DEFAULT ''"
                    )

                if "rut" not in existing_cols:
                    cursor.execute(
                        "ALTER TABLE users ADD COLUMN rut TEXT DEFAULT ''"
                    )

                conn.commit()
        finally:
            conn.close()

    def create(self, user: UserAccount) -> UserAccount:
        p = self._placeholder()

        query = (
            f"INSERT INTO users (email, password_hash, role, full_name, rut) "
            f"VALUES ({p}, {p}, {p}, {p}, {p})"
        )

        conn = self.db.get_connection()

        try:
            cursor = conn.cursor()
            cursor.execute(
                query,
                (
                    user.email,
                    user.password_hash,
                    user.role,
                    user.full_name,
                    user.rut,
                ),
            )

            conn.commit()
            user.id = cursor.lastrowid

            return user
        finally:
            conn.close()

    def update_admin_details(
        self,
        email: str,
        full_name: str,
        rut: str,
    ) -> None:
        p = self._placeholder()

        query = (
            f"UPDATE users SET full_name = {p}, rut = {p} "
            f"WHERE email = {p} AND role = 'ADMIN'"
        )

        conn = self.db.get_connection()

        try:
            cursor = conn.cursor()
            cursor.execute(query, (full_name, rut, email))
            conn.commit()
        finally:
            conn.close()

    def get_by_email(self, email: str) -> Optional[UserAccount]:
        p = self._placeholder()

        query = (
            f"SELECT id, email, password_hash, role, full_name, rut "
            f"FROM users WHERE email = {p}"
        )

        conn = self.db.get_connection()

        try:
            cursor = conn.cursor()
            cursor.execute(query, (email,))
            row = cursor.fetchone()

            return self._map_row(row) if row else None
        finally:
            conn.close()

    def get_by_rut(self, rut: str) -> Optional[UserAccount]:
        p = self._placeholder()

        query = (
            f"SELECT id, email, password_hash, role, full_name, rut "
            f"FROM users WHERE rut = {p}"
        )

        conn = self.db.get_connection()

        try:
            cursor = conn.cursor()
            cursor.execute(query, (rut,))
            row = cursor.fetchone()

            return self._map_row(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def _map_row(row) -> UserAccount:
        return UserAccount(
            id=row[0],
            email=row[1],
            password_hash=row[2],
            role=row[3],
            full_name=row[4] or "",
            rut=row[5] or "",
        )
