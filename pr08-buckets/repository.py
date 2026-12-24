import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS vehicles (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    plate  TEXT NOT NULL UNIQUE,
    model  TEXT NOT NULL,
    year   INTEGER NOT NULL,
    driver TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS vehicle_files (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id),
    kind       TEXT NOT NULL,
    file_name  TEXT NOT NULL,
    storage    TEXT NOT NULL,
    file_key   TEXT NOT NULL,
    size       INTEGER NOT NULL,
    sha256     TEXT NOT NULL
);
"""


class VehicleRepository:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(SCHEMA)

    def _write(self, sql, params):
        with self.db:
            return self.db.execute(sql, params)

    def create(self, plate, model, year, driver) -> int:
        return self._write(
            "INSERT INTO vehicles (plate, model, year, driver) VALUES (?, ?, ?, ?)",
            (plate, model, year, driver)).lastrowid

    def update(self, vehicle_id, plate, model, year, driver):
        self._write(
            "UPDATE vehicles SET plate = ?, model = ?, year = ?, driver = ? WHERE id = ?",
            (plate, model, year, driver, vehicle_id))

    def delete(self, vehicle_id):
        self._write("DELETE FROM vehicles WHERE id = ?", (vehicle_id,))

    def get(self, vehicle_id):
        return self.db.execute(
            "SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()

    def all(self):
        return self.db.execute("SELECT * FROM vehicles ORDER BY id").fetchall()

    def add_file(self, vehicle_id, kind, file_name, storage, file_key, size, sha256) -> int:
        return self._write(
            "INSERT INTO vehicle_files (vehicle_id, kind, file_name, storage, file_key,"
            " size, sha256) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (vehicle_id, kind, file_name, storage, file_key, size, sha256)).lastrowid

    def files(self, vehicle_id):
        return self.db.execute(
            "SELECT * FROM vehicle_files WHERE vehicle_id = ? ORDER BY id",
            (vehicle_id,)).fetchall()

    def get_file(self, file_id):
        return self.db.execute(
            "SELECT * FROM vehicle_files WHERE id = ?", (file_id,)).fetchone()

    def delete_file(self, file_id):
        self._write("DELETE FROM vehicle_files WHERE id = ?", (file_id,))
