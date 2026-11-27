"""Catálogo persistente: PostgreSQL en Render o SQLite para ejecución local."""
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path


def data_directory():
    configured = os.environ.get("APP_DATA_DIR")
    path = Path(configured) if configured else Path(__file__).resolve().parent / "data"
    path.mkdir(parents=True, exist_ok=True)
    return path


class Catalogo:
    def __init__(self, database=None):
        self.database_url = os.environ.get("DATABASE_URL", "").replace("postgres://", "postgresql://", 1)
        self.is_postgres = bool(self.database_url)
        self.database = None
        if not self.is_postgres:
            self.database = Path(database) if database else data_directory() / "exportaciones.sqlite3"
            self.database.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        if self.is_postgres:
            import psycopg
            from psycopg.rows import dict_row
            return psycopg.connect(self.database_url, row_factory=dict_row, connect_timeout=10)
        connection = sqlite3.connect(self.database, timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _sql(self, statement):
        return statement.replace("?", "%s") if self.is_postgres else statement

    def _initialize(self):
        with closing(self._connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS catalogo (
                sku TEXT PRIMARY KEY,
                nombre TEXT NOT NULL,
                unid_caja INTEGER NOT NULL CHECK(unid_caja > 0),
                peso_caja_neto REAL NOT NULL CHECK(peso_caja_neto >= 0),
                tara_caja REAL NOT NULL DEFAULT 0.78 CHECK(tara_caja >= 0)
            )""")
            count = db.execute("SELECT COUNT(*) AS total FROM catalogo").fetchone()["total"]
            if count == 0:
                seed = Path(__file__).resolve().parent / "catalogo.json"
                if seed.exists():
                    records = json.loads(seed.read_text(encoding="utf-8"))
                    db.executemany(
                        self._sql("INSERT INTO catalogo VALUES (?, ?, ?, ?, ?) ON CONFLICT(sku) DO NOTHING"),
                        [(sku.upper(), p["nombre"], int(p["unid_caja"]),
                          float(p["peso_caja_neto"]), float(p.get("tara_caja", max(0, p.get("peso_caja_bruto", 0) - p["peso_caja_neto"]))))
                         for sku, p in records.items()]
                    )

    def obtener_todos(self):
        with closing(self._connect()) as db, db:
            rows = db.execute("SELECT * FROM catalogo ORDER BY sku").fetchall()
        return {r["sku"]: {"nombre": r["nombre"], "unid_caja": r["unid_caja"],
                            "peso_caja_neto": r["peso_caja_neto"], "tara_caja": r["tara_caja"],
                            "peso_caja_bruto": r["peso_caja_neto"] + r["tara_caja"]} for r in rows}

    def obtener_producto(self, sku):
        return self.obtener_todos().get(str(sku or "").upper())

    def agregar_referencia(self, sku, nombre, unid_caja, peso_caja_neto, tara_caja=0.78):
        sql = """INSERT INTO catalogo (sku, nombre, unid_caja, peso_caja_neto, tara_caja)
            VALUES (?, ?, ?, ?, ?) ON CONFLICT(sku) DO UPDATE SET
            nombre=excluded.nombre, unid_caja=excluded.unid_caja,
            peso_caja_neto=excluded.peso_caja_neto, tara_caja=excluded.tara_caja"""
        with closing(self._connect()) as db, db:
            db.execute(self._sql(sql), (sku.upper(), nombre, unid_caja, peso_caja_neto, tara_caja))
        return self.obtener_producto(sku)

    def actualizar_referencia(self, sku, nombre, unid_caja, peso_caja_neto, tara_caja=0.78):
        sql = """UPDATE catalogo SET nombre=?, unid_caja=?, peso_caja_neto=?, tara_caja=?
            WHERE sku=?"""
        with closing(self._connect()) as db, db:
            result = db.execute(self._sql(sql), (nombre, unid_caja, peso_caja_neto, tara_caja, sku.upper()))
            if result.rowcount == 0:
                return None
        return self.obtener_producto(sku)
