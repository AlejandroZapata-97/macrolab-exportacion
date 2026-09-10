import os
from flask import Flask, render_template, request, jsonify
from catalogo import Catalogo

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=os.path.join(BASE_DIR, 'templates'))

cat = Catalogo()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/catalogo", methods=["GET"])
def get_catalogo():
    return jsonify(cat.obtener_todos())

@app.route("/api/catalogo/agregar", methods=["POST"])
def agregar_referencia():
    data = request.json
    sku = data.get("sku", "").strip().upper()
    nombre = data.get("nombre", "").strip()
    unid_caja = int(data.get("unid_caja", 0))
    peso_neto = float(data.get("peso_caja_neto", 0.0))
    tara_caja = float(data.get("tara_caja", 0.0))

    if not sku or not nombre or unid_caja <= 0:
        return jsonify({"success": False, "error": "Campos incompletos o inválidos"}), 400

    cat.agregar_referencia(sku, nombre, unid_caja, peso_neto, tara_caja)
    return jsonify({"success": True, "catalogo": cat.obtener_todos()})

@app.route("/api/calcular", methods=["POST"])
def calcular():
    data = request.json
    raw_items = data.get("items", [])
    
    # Constante fija de tara de estiba
    PESO_ESTIBA_KG = 7.0

    items_calculados = []
    tot_unidades = 0
    tot_cajas = 0
    tot_peso_neto = 0.0
    tot_peso_bruto = 0.0
    pallets_set = set()

    for item in raw_items:
        sku = item.get("sku")
        p = cat.obtener_producto(sku)
        unidades = int(item.get("unidades", 0))
        unid_caja = p.get("unid_caja", 1)
        
        cajas = int(unidades / unid_caja) if unid_caja else 0
        peso_neto = cajas * p.get("peso_caja_neto", 0)
        peso_bruto_cajas = cajas * p.get("peso_caja_bruto", 0)
        
        # Peso extra de Vinipel Stretch y Esquineros por item/palet
        peso_extra_stretch = float(item.get("peso_extra", 0.0))
        
        pallet_no = item.get("pallet_no", 1)
        pallets_set.add(pallet_no)

        peso_bruto_item = peso_bruto_cajas + peso_extra_stretch

        tot_unidades += unidades
        tot_cajas += cajas
        tot_peso_neto += peso_neto
        tot_peso_bruto += peso_bruto_item

        items_calculados.append({
            "pallet_no": pallet_no,
            "sku": sku,
            "descripcion": p.get("nombre", "Desconocido"),
            "unidades": unidades,
            "cajas": cajas,
            "peso_neto": round(peso_neto, 2),
            "peso_bruto": round(peso_bruto_item, 2),
            "lote": item.get("lote", ""),
            "orden": item.get("orden", ""),
            "vencimiento": item.get("vencimiento", ""),
            "medidas": item.get("medidas", ""),
            "peso_extra": round(peso_extra_stretch, 2)
        })

    # Tara por cantidad de estibas únicas
    tara_estibas_total = len(pallets_set) * PESO_ESTIBA_KG
    tot_peso_bruto_final = tot_peso_bruto + tara_estibas_total

    return jsonify({
        "items": items_calculados,
        "totales": {
            "unidades": tot_unidades,
            "cajas": tot_cajas,
            "total_pallets": len(pallets_set),
            "peso_neto": round(tot_peso_neto, 2),
            "peso_bruto": round(tot_peso_bruto_final, 2),
            "tara_estibas": round(tara_estibas_total, 2)
        }
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)