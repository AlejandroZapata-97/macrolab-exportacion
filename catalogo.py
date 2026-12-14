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

    def _executemany(self, db, statement, rows):
        if self.is_postgres:
            with db.cursor() as cursor:
                cursor.executemany(statement, rows)
        else:
            db.executemany(statement, rows)

    def _initialize(self):
        with closing(self._connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS catalogo (
                sku TEXT PRIMARY KEY,
                nombre TEXT NOT NULL,
                unid_caja INTEGER NOT NULL CHECK(unid_caja > 0),
                peso_caja_neto REAL NOT NULL CHECK(peso_caja_neto >= 0),
                tara_caja REAL NOT NULL DEFAULT 0.78 CHECK(tara_caja >= 0)
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS embarques (
                id TEXT PRIMARY KEY,
                factura TEXT NOT NULL,
                fecha_envio TEXT NOT NULL,
                empresa TEXT NOT NULL,
                telefono TEXT NOT NULL,
                direccion TEXT NOT NULL,
                codigo_postal TEXT NOT NULL,
                ciudad_pais TEXT NOT NULL,
                creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                actualizado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS embarque_items (
                id TEXT NOT NULL,
                embarque_id TEXT NOT NULL,
                posicion INTEGER NOT NULL,
                tipo_empaque TEXT NOT NULL,
                pallet_no TEXT NOT NULL,
                sku TEXT NOT NULL,
                nombre TEXT NOT NULL,
                unidades INTEGER NOT NULL CHECK(unidades >= 0),
                lote TEXT NOT NULL,
                po TEXT NOT NULL,
                expiry TEXT NOT NULL,
                medidas TEXT NOT NULL,
                peso_extra REAL NOT NULL CHECK(peso_extra >= 0),
                PRIMARY KEY (embarque_id, id),
                FOREIGN KEY (embarque_id) REFERENCES embarques(id) ON DELETE CASCADE
            )""")
            count = db.execute("SELECT COUNT(*) AS total FROM catalogo").fetchone()["total"]
            if count == 0:
                seed = Path(__file__).resolve().parent / "catalogo.json"
                if seed.exists():
                    records = json.loads(seed.read_text(encoding="utf-8"))
                    self._executemany(
                        db,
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

    def guardar_embarque(self, embarque, items):
        upsert = """INSERT INTO embarques
            (id, factura, fecha_envio, empresa, telefono, direccion, codigo_postal, ciudad_pais)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET factura=excluded.factura,
            fecha_envio=excluded.fecha_envio, empresa=excluded.empresa,
            telefono=excluded.telefono, direccion=excluded.direccion,
            codigo_postal=excluded.codigo_postal, ciudad_pais=excluded.ciudad_pais,
            actualizado_en=CURRENT_TIMESTAMP"""
        with closing(self._connect()) as db, db:
            db.execute(self._sql(upsert), (
                embarque["id"], embarque["factura"], embarque["fecha"], embarque["empresa"],
                embarque["telefono"], embarque["direccion"], embarque["codigo_postal"], embarque["ciudad_pais"]
            ))
            db.execute(self._sql("DELETE FROM embarque_items WHERE embarque_id=?"), (embarque["id"],))
            insert_item = self._sql("""INSERT INTO embarque_items
                (id, embarque_id, posicion, tipo_empaque, pallet_no, sku, nombre, unidades,
                 lote, po, expiry, medidas, peso_extra)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""")
            self._executemany(db, insert_item, [(
                str(item.get("id") or f'{embarque["id"]}-{pos}'), embarque["id"], pos,
                str(item.get("tipo_empaque", "Pallet")), str(item.get("pallet_no", 1)),
                str(item["sku"]).upper(), str(item.get("nombre", "")), int(item["unidades"]),
                str(item.get("lote", "")), str(item.get("po", "")), str(item.get("expiry", "")),
                str(item.get("medidas", "")), float(item.get("peso_extra", 0))
            ) for pos, item in enumerate(items)])
        return self.obtener_embarque(embarque["id"])

    def obtener_embarques(self):
        with closing(self._connect()) as db, db:
            rows = db.execute("""SELECT id, factura, fecha_envio, empresa, actualizado_en
                FROM embarques ORDER BY actualizado_en DESC, creado_en DESC""").fetchall()
        return [dict(row) for row in rows]

    def obtener_embarque(self, embarque_id):
        with closing(self._connect()) as db, db:
            row = db.execute(self._sql("SELECT * FROM embarques WHERE id=?"), (embarque_id,)).fetchone()
            if row is None:
                return None
            embarque = dict(row)
            rows = db.execute(self._sql("""SELECT id, tipo_empaque, pallet_no, sku, nombre, unidades,
                lote, po, expiry, medidas, peso_extra FROM embarque_items
                WHERE embarque_id=? ORDER BY posicion"""), (embarque_id,)).fetchall()
        embarque["items"] = [dict(item) for item in rows]
        for item in embarque["items"]:
            item["unidades"] = int(item["unidades"])
            item["peso_extra"] = float(item["peso_extra"])
            if item["pallet_no"].isdigit():
                item["pallet_no"] = int(item["pallet_no"])
        return embarque
