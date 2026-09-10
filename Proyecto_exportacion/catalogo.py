import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CATALOGO_FILE = os.path.join(BASE_DIR, 'catalogo.json')

DEFAULT_CATALOGO = {
    "PT0368": {
        "nombre": "DENTAL FLOSS MENTA 5 YRDS X 2880 UND",
        "unid_caja": 2880,
        "peso_caja_neto": 11.16,
        "peso_caja_bruto": 11.94,
        "usa_estiba": True
    },
    "PT0390": {
        "nombre": "SEDA DENTAL UKELELE MENTA 400M PERU",
        "unid_caja": 10,
        "peso_caja_neto": 0.97,
        "peso_caja_bruto": 1.06,
        "usa_estiba": True
    },
    "PT0391": {
        "nombre": "SEDA DENTAL UKELELE TUTTI 400M PERU",
        "unid_caja": 10,
        "peso_caja_neto": 0.97,
        "peso_caja_bruto": 1.06,
        "usa_estiba": True
    },
    "PT0392": {
        "nombre": "SEDA DENTAL UKELELE MENTA 50M PERU",
        "unid_caja": 24,
        "peso_caja_neto": 0.54,
        "peso_caja_bruto": 0.62,
        "usa_estiba": True
    },
    "PT0393": {
        "nombre": "SEDA DENTAL UKELELE TUTTI 50M PERU",
        "unid_caja": 24,
        "peso_caja_neto": 0.54,
        "peso_caja_bruto": 0.62,
        "usa_estiba": True
    },
    "PT0394": {
        "nombre": "SEDA DENTAL UKELELE CANELA 50M PERU",
        "unid_caja": 24,
        "peso_caja_neto": 0.54,
        "peso_caja_bruto": 0.62,
        "usa_estiba": True
    },
    "PT0395": {
        "nombre": "SEDA DENTAL UKELELE CANELA 400M PERU",
        "unid_caja": 10,
        "peso_caja_neto": 0.97,
        "peso_caja_bruto": 1.06,
        "usa_estiba": True
    }
}

class Catalogo:
    def __init__(self, filepath=CATALOGO_FILE):
        self.filepath = filepath
        self.productos = self.cargar()

    def cargar(self):
        if not os.path.exists(self.filepath):
            self.guardar_datos(DEFAULT_CATALOGO)
            return DEFAULT_CATALOGO.copy()
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return DEFAULT_CATALOGO.copy()

    def guardar_datos(self, datos):
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=4)

    def guardar(self):
        self.guardar_datos(self.productos)

    def obtener_todos(self):
        return self.productos

    def obtener_producto(self, sku):
        return self.productos.get(sku, {})

    def agregar_referencia(self, sku, nombre, unid_caja, peso_caja_neto, tara_caja):
        sku = sku.strip().upper()
        self.productos[sku] = {
            "nombre": nombre.strip(),
            "unid_caja": int(unid_caja),
            "peso_caja_neto": float(peso_caja_neto),
            "peso_caja_bruto": round(float(peso_caja_neto) + float(tara_caja), 2),
            "usa_estiba": True
        }
        self.guardar()
        return self.productos[sku]