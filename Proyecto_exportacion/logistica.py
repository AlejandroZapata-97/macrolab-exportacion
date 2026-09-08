import math
from catalogo import catalogo 

PESO_ESTIBA_PLASTICA_KG = 7.0  # Constante de peso por estiba plástica (7 kg)

class LogisticsCalculator:
    @classmethod
    def calcular_item(cls, item: dict) -> dict:
        sku = item.get("sku")
        unidades = int(item.get("unidades", 0))
        
        if sku not in catalogo:
            raise ValueError(f"SKU '{sku}' no existe en el catálogo.")

        p = catalogo[sku]
        cajas = math.ceil(unidades / p["unid_caja"]) if p["unid_caja"] > 0 else 0
        peso_neto = round(cajas * p["peso_caja_neto"], 2)
        peso_bruto_cajas = round(cajas * p["peso_caja_bruto"], 2)

        return {
            "id": item.get("id"),
            "pallet_no": item.get("pallet_no", 1),
            "sku": sku,
            "nombre": p["nombre"],
            "unidades": unidades,
            "cajas": cajas,
            "peso_neto": peso_neto,
            "peso_bruto": peso_bruto_cajas,
            "lote": item.get("lote", "-"),
            "po": item.get("po", "-"),
            "expiry": item.get("expiry", "-"),
            "medidas": item.get("medidas", "100*120*140")
        }

    @classmethod
    def procesar_embarque(cls, items_solicitados: list) -> dict:
        resumen_items = []
        totales = {"unidades": 0, "cajas": 0, "peso_neto": 0.0, "peso_bruto": 0.0, "total_pallets": 0, "peso_estibas": 0.0}
        pallets_unicos = set()

        for item in items_solicitados:
            calc = cls.calcular_item(item)
            resumen_items.append(calc)

            totales["unidades"] += calc["unidades"]
            totales["cajas"] += calc["cajas"]
            totales["peso_neto"] += calc["peso_neto"]
            totales["peso_bruto"] += calc["peso_bruto"]
            pallets_unicos.add(calc["pallet_no"])

        num_pallets = len(pallets_unicos) if items_solicitados else 0
        peso_total_estibas = num_pallets * PESO_ESTIBA_PLASTICA_KG

        totales["peso_neto"] = round(totales["peso_neto"], 2)
        totales["peso_bruto"] = round(totales["peso_bruto"] + peso_total_estibas, 2)
        totales["total_pallets"] = num_pallets
        totales["peso_estibas"] = peso_total_estibas

        return {"items": resumen_items, "totales": totales}